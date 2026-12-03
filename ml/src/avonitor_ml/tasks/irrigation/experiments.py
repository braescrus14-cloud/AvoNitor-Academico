"""Experimentos que respaldan las decisiones del modelo de riego (`docs/ml/modelos.md`, sección 5).

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.experiments`

1. **Sensor de suelo:** el mismo modelo con el YL-100 como está, calibrado en campo y con un
   sensor capacitivo. Dice cuánto limita el sensor frente al algoritmo.
2. **Ablación:** el modelo sin el historial de riego y sin la estación del año. Dice cuánto
   depende de cada grupo de features.

Todo se mide con validación cruzada agrupada por finca (una finca nunca está a la vez en
entrenamiento y prueba) y Gradient Boosting con los mismos hiperparámetros.
"""

import argparse
import copy
import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold, cross_val_predict

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.common.paths import REPORTS_DIR
from avonitor_ml.tasks.irrigation.evaluate import best_threshold, classification_metrics
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset

logger = logging.getLogger(__name__)

EXPERIMENT_ROWS = 60000
IRRIGATION_HISTORY = ("irrigation_hours_24h", "hours_since_irrigation")
SEASON = ("season_sin", "season_cos")
# Sonda calibrada en campo (gravimetría, umbrales.md 6.1) y mantenida: casi sin desfase,
# curva lineal, sin corrosión ni sal.
CALIBRATED_SOIL = {
    "gain": [0.98, 1.02],
    "offset_sd_pct": 1.0,
    "curve_exponent": [1.0, 1.0],
    "drift_pct_per_year": [0.0, 0.0],
}
CAPACITIVE_NOISE_SD_PCT = 0.5


def _model(seed: int) -> HistGradientBoostingClassifier:
    """Gradient Boosting con hiperparámetros fijos para comparar escenarios entre sí."""
    return HistGradientBoostingClassifier(
        learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
        max_iter=500, early_stopping=True, random_state=seed,
    )  # fmt: skip


def cross_validated(
    dataset: pd.DataFrame, columns: list[str], config: dict[str, Any], seed: int
) -> dict[str, Any]:
    """Métricas fuera de pliegue, con el umbral que maximiza F1."""
    target = dataset[TARGET].to_numpy()
    score = cross_val_predict(
        _model(seed), dataset[columns], target, groups=dataset["site_id"],
        cv=GroupKFold(n_splits=config["training"]["cv_folds"]), method="predict_proba",
        n_jobs=config["training"]["n_jobs"],
    )[:, 1]  # fmt: skip
    threshold = best_threshold(target, score, config["training"]["threshold_grid"])
    metrics = classification_metrics(target, score >= threshold, score)
    metrics["threshold"] = threshold
    metrics["rule_v1_f1"] = classification_metrics(target, dataset["rule_v1"].to_numpy())["f1"]
    return metrics


def _calibrated(sim_config: dict[str, Any]) -> None:
    sim_config["sensors"]["soil"].update(CALIBRATED_SOIL)
    sim_config["sensors"]["salinity"]["rate_per_year"] = 0


def _capacitive(sim_config: dict[str, Any]) -> None:
    _calibrated(sim_config)
    sim_config["sensors"]["soil"]["noise_sd_pct"] = CAPACITIVE_NOISE_SD_PCT


SENSOR_SCENARIOS: dict[str, Callable[[dict[str, Any]], None]] = {
    "YL-100 como está (sin calibrar en campo)": lambda sim_config: None,
    "YL-100 calibrado en campo y mantenido": _calibrated,
    "Sensor capacitivo calibrado": _capacitive,
}


def run(rows: int, seed: int) -> dict[str, Any]:
    """Corre los dos experimentos y devuelve sus métricas."""
    config = load_task_config("irrigation")
    base_sim = load_task_config("irrigation_simulation")
    columns = [*config["features"], *config["temporal_features"]]
    results: dict[str, Any] = {"sensor": {}, "ablation": {}}
    for name, change in SENSOR_SCENARIOS.items():
        sim_config = copy.deepcopy(base_sim)
        change(sim_config)
        dataset, _ = build_dataset(sim_config, config, seed, rows)
        results["sensor"][name] = cross_validated(dataset, columns, config, seed)
        logger.info("%s: F1 %.3f", name, results["sensor"][name]["f1"])
        if name.startswith("YL-100 como"):
            baseline = dataset
    ablations = {
        "Completo": (),
        "Sin historial de riego": IRRIGATION_HISTORY,
        "Sin estación del año": SEASON,
        "Sin historial de riego ni estación": IRRIGATION_HISTORY + SEASON,
    }
    for name, dropped in ablations.items():
        kept = [column for column in columns if column not in dropped]
        results["ablation"][name] = cross_validated(baseline, kept, config, seed)
    return results


def write(results: dict[str, Any], output_dir: Path, version: str) -> Path:
    """Guarda `experiments.json` y `experiments.md` junto al informe del modelo."""
    folder = output_dir / version
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "experiments.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = ["# Experimentos del modelo de riego", ""]
    for title, key in (("Sensor de suelo", "sensor"), ("Ablación de features", "ablation")):
        lines += [
            f"## {title}",
            "",
            "| Escenario | F1 | Exactitud | AUC-ROC | AUC-PR | Umbral | F1 regla R1-R6 |",
            "|---|---|---|---|---|---|---|",
        ]
        for name, values in results[key].items():
            lines.append(
                f"| {name} | {values['f1']:.3f} | {values['accuracy']:.3f} "
                f"| {values['roc_auc']:.3f} | {values['average_precision']:.3f} "
                f"| {values['threshold']:.2f} | {values['rule_v1_f1']:.3f} |"
            )
        lines.append("")
    (folder / "experiments.md").write_text("\n".join(lines), encoding="utf-8")
    return folder


def main() -> None:
    """Corre los experimentos y los guarda en `ml/reports/irrigation/<versión>/`."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rows", type=int, default=EXPERIMENT_ROWS)
    parser.add_argument("--seed", type=int, default=load_task_config("irrigation")["random_state"])
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR / "irrigation")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    training = load_task_config("irrigation")["training"]
    with limit_cores(training["n_jobs"]):
        results = run(args.rows, args.seed)
    version = training["model_version"]
    logger.info("Experimentos en %s", write(results, args.reports_dir, version))


if __name__ == "__main__":
    main()
