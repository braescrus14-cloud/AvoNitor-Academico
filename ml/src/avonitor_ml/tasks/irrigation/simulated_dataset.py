"""Arma el dataset v2 del riego con el simulador agrohidrológico (`ml/data/processed/`).

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.simulated_dataset`

Cada fila es una decisión (finca, hora) con:
- las features que vería el modelo (`features` y `temporal_features` de `irrigation.yaml`);
- la etiqueta física `irrigation_recommended` (`simulation/labels.py`);
- dos líneas base para comparar: la regla R1-R6 (`rule_v1`) y el firmware v1.5 (`firmware_v15`);
- columnas de revisión que **no son features**: la finca y sus rasgos ocultos, la fase de ENSO,
  la sequía, las fallas activas, etc. Sirven para medir el modelo por escenario.
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.paths import DATA_DIR
from avonitor_ml.tasks.irrigation.labeling import (
    REQUIRED_COLUMNS,
    TARGET,
    LabelingThresholds,
    label_irrigation,
)
from avonitor_ml.tasks.irrigation.simulation.episodes import HOURS_PER_DAY
from avonitor_ml.tasks.irrigation.simulation.features import (
    check_feature_lists,
    decision_features,
)
from avonitor_ml.tasks.irrigation.simulation.labels import cold_limits, decision_labels
from avonitor_ml.tasks.irrigation.simulation.management import hysteresis_states
from avonitor_ml.tasks.irrigation.simulation.scenario import (
    Simulation,
    run_simulation,
    site_summary,
)

logger = logging.getLogger(__name__)

OUTPUT_DIR = DATA_DIR / "processed" / "irrigation"
NEAR_WATER_M = 200.0
BASELINE_SENSOR = "dht22"


def sample_decisions(
    simulation: Simulation, rows: int, config: dict[str, Any], rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Sortea decisiones uniformes en fincas y horas, con historia y horizonte completos."""
    n_sites, n_hours = simulation.theta_start.shape
    first = config["warmup_days"] * HOURS_PER_DAY
    last = n_hours - config["label"]["horizon_h"]
    return rng.integers(0, n_sites, rows), rng.integers(first, last + 1, rows)


def baseline_predictions(
    features: pd.DataFrame, firmware_latched: np.ndarray, irr_config: dict
) -> pd.DataFrame:
    """Lo que habrían decidido la regla R1-R6 y la histéresis del firmware v1.5 en cada decisión.

    La regla no etiqueta filas incompletas: ahí no recomienda regar, como el sistema (RF-16).
    El firmware decide con su lectura local, que existe aunque el nodo esté sin conexión.
    """
    complete = features[list(REQUIRED_COLUMNS)].notna().all(axis=1)
    rule = np.zeros(len(features), dtype=int)
    if complete.any():
        thresholds = LabelingThresholds.most_conservative(irr_config, BASELINE_SENSOR)
        labeled = label_irrigation(features.loc[complete, list(REQUIRED_COLUMNS)], thresholds)
        rule[complete.to_numpy()] = labeled[TARGET].to_numpy()
    return pd.DataFrame({"rule_v1": rule, "firmware_v15": firmware_latched.astype(int)})


def review_columns(
    simulation: Simulation, site_index: np.ndarray, hour_index: np.ndarray
) -> pd.DataFrame:
    """Rasgos ocultos de la finca y escenario activo en cada decisión (no son features)."""
    sites, weather, faults = simulation.sites, simulation.weather, simulation.faults

    def at(values: np.ndarray) -> np.ndarray:
        return values[site_index, hour_index]

    return pd.DataFrame(
        {
            "site_id": sites.site_id[site_index],
            "time": at(weather.timestamps),
            "location": sites.location[site_index],
            "variety": sites.variety[site_index],
            "soil_texture": sites.soil_texture[site_index],
            "management": sites.management[site_index],
            "dht_type": simulation.profiles.dht_type[site_index],
            "near_water": sites.water_distance_m[site_index] < NEAR_WATER_M,
            "slope_pct": sites.slope_pct[site_index],
            "enso_phase": at(weather.enso_phase),
            "drought": at(weather.drought),
            "heatwave": at(weather.heatwave),
            "frost": at(weather.frost),
            "soil_stuck": at(faults.soil_stuck),
            "soil_disconnected": at(faults.soil_disconnected),
            "node_offline": at(faults.node_offline),
            "dht_dropout": at(faults.dht_dropout),
            "pump_failure": at(simulation.pump_failure),
            "soil_drift_pct": simulation.profiles.soil_drift_pct_per_h[site_index] * hour_index,
        }
    )


def build_dataset(
    sim_config: dict[str, Any],
    irr_config: dict[str, Any],
    seed: int,
    rows: int,
    sites: int | None = None,
) -> tuple[pd.DataFrame, Simulation]:
    """Simula las fincas y devuelve el dataset de decisiones y la simulación."""
    simulation = run_simulation(sim_config, seed, sites)
    rng = np.random.default_rng(seed + 1)
    site_index, hour_index = sample_decisions(simulation, rows, sim_config, rng)
    features = decision_features(simulation, site_index, hour_index, irr_config)
    check_feature_lists(features, irr_config)
    labels = decision_labels(
        simulation,
        site_index,
        hour_index,
        sim_config["label"]["horizon_h"],
        cold_limits(simulation.sites.variety, irr_config),
    )
    firmware = sim_config["management"]["firmware"]
    latched = hysteresis_states(
        simulation.soil_local_pct, firmware["trigger_pct"], firmware["stop_pct"]
    )
    baselines = baseline_predictions(features, latched[site_index, hour_index], irr_config)
    dataset = pd.concat(
        [review_columns(simulation, site_index, hour_index), features, labels, baselines], axis=1
    )
    return dataset.sort_values(["site_id", "time"], ignore_index=True), simulation


def summarize(dataset: pd.DataFrame, sim_config: dict[str, Any], seed: int) -> dict[str, Any]:
    """Resumen del dataset: tamaño, balance y cuánto acierta cada línea base."""

    def accuracy(column: str) -> float:
        return round(float((dataset[column] == dataset[TARGET]).mean()), 4)

    return {
        "dataset_version": sim_config["dataset_version"],
        "climate_source": sim_config["climate_source"],
        "seed": seed,
        "rows": len(dataset),
        "sites": int(dataset["site_id"].nunique()),
        "period": [str(dataset["time"].min()), str(dataset["time"].max())],
        "positive_share": round(float(dataset[TARGET].mean()), 4),
        "baseline_accuracy": {name: accuracy(name) for name in ("rule_v1", "firmware_v15")},
        "positive_share_by": {
            column: dataset.groupby(column)[TARGET].mean().round(4).to_dict()
            for column in ("variety", "soil_texture", "management", "enso_phase")
        },
        "scenario_rows": {
            column: int(dataset[column].sum())
            for column in (
                "drought",
                "heatwave",
                "frost",
                "soil_stuck",
                "soil_disconnected",
                "node_offline",
                "pump_failure",
                "near_water",
            )
        },
    }


def save(dataset: pd.DataFrame, simulation: Simulation, summary: dict, output_dir: Path) -> None:
    """Guarda el dataset, la tabla de fincas y el resumen."""
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"simulated-{summary['dataset_version']}"
    dataset.to_csv(output_dir / f"{stem}.csv.gz", index=False)
    site_summary(simulation).to_csv(output_dir / f"{stem}-sites.csv", index=False)
    (output_dir / f"{stem}.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )


def main() -> None:
    """Lee los argumentos, arma el dataset v2 y lo guarda."""
    sim_config = load_task_config("irrigation_simulation")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", type=int, default=sim_config["decision_rows"])
    parser.add_argument("--seed", type=int, default=sim_config["seed"])
    parser.add_argument("--sites", type=int, default=sim_config["sites"])
    parser.add_argument(
        "--climate", choices=["open_meteo", "synthetic"], default=sim_config["climate_source"]
    )
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sim_config["climate_source"] = args.climate
    dataset, simulation = build_dataset(
        sim_config, load_task_config("irrigation"), args.seed, args.rows, args.sites
    )
    summary = summarize(dataset, sim_config, args.seed)
    save(dataset, simulation, summary, args.output_dir)
    logger.info(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
