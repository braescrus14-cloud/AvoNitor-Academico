"""¿Cómo decide el modelo en las primeras semanas de un nodo (arranque en frío)?

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_cold_start`

El dataset v2 sortea decisiones desde el día 7 de cada finca, con la historia completa del nodo,
así que casi nunca ve un nodo recién instalado. Aquí se instala el nodo en una hora al azar de cada
finca de prueba (sin lecturas ni riegos antes) y se mide el modelo `days` días después, frente
al mismo modelo en las mismas horas con la historia completa. El modelo es el Gradient Boosting
de producción, reentrenado igual que `train.py` (mismas fincas y umbral fuera de pliegue).
Escribe `ml/reports/irrigation/revision-modelos/cold_start.{json,md}`.
"""

import argparse
import dataclasses
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, cross_val_predict

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.common.paths import REPORTS_DIR
from avonitor_ml.tasks.irrigation.evaluate import best_threshold, classification_metrics
from avonitor_ml.tasks.irrigation.hourly_features import HourlyInputs, feature_arrays
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.review_models import REPORT_FOLDER, build_estimator
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset
from avonitor_ml.tasks.irrigation.simulation.episodes import HOURS_PER_DAY
from avonitor_ml.tasks.irrigation.simulation.features import hourly_inputs
from avonitor_ml.tasks.irrigation.simulation.labels import cold_limits, decision_labels
from avonitor_ml.tasks.irrigation.train import GROUP_COLUMN, split_sites

logger = logging.getLogger(__name__)

SENSORS = ("soil_moisture_pct", "air_temperature_c", "air_humidity_pct", "light_detected")
PER_THOUSAND = 1000


def installed(inputs: HourlyInputs, install_hour: np.ndarray) -> HourlyInputs:
    """La serie como la vería el core si cada nodo se instaló en `install_hour` (uno por sitio).

    Antes de instalarlo no hay lecturas (`NaN`) ni riegos registrados; el clima se conserva.
    """
    before = np.arange(inputs.soil_moisture_pct.shape[1])[None, :] < install_hour[:, None]
    masked = {name: np.where(before, np.nan, getattr(inputs, name)) for name in SENSORS}
    return dataclasses.replace(inputs, irrigated=inputs.irrigated & ~before, **masked)


def _sites(inputs: HourlyInputs, rows: np.ndarray) -> HourlyInputs:
    """Solo los sitios `rows` de la serie."""
    values = {
        field.name: getattr(inputs, field.name)[rows]
        for field in dataclasses.fields(inputs)
        if field.name != "variety"
    }
    return HourlyInputs(**values, variety=[inputs.variety[i] for i in rows])


def _metrics(y: np.ndarray, score: np.ndarray, threshold: float) -> dict[str, Any]:
    metrics = classification_metrics(y, score >= threshold, score)
    return {
        "roc_auc": metrics.get("roc_auc"),
        "f1": metrics["f1"],
        "recall": metrics["recall"],
        "false_irrigations_per_1000": round(
            metrics["confusion_matrix"]["false_positive"] / len(y) * PER_THOUSAND, 1
        ),
        "mean_probability": round(float(score.mean()), 3),
        "positive_share": round(float(y.mean()), 3),
    }


def run(seed: int) -> dict[str, Any]:
    """Entrena el modelo de producción y lo mide con nodos recién instalados."""
    config = load_task_config("irrigation")
    review = load_task_config("irrigation_review")
    sim_config = load_task_config("irrigation_simulation")
    training = config["training"]
    columns = [*config["features"], *config["temporal_features"]]
    dataset, simulation = build_dataset(sim_config, config, seed, sim_config["decision_rows"])
    train_index, test_index = split_sites(dataset, training["test_sites_share"], seed)
    train = dataset.iloc[train_index]
    train = train[train["variety"] != training["holdout_variety"]]
    spec = review["candidates"]["gradient_boosting"]
    y_train = train[TARGET].to_numpy()
    out_of_fold = cross_val_predict(
        build_estimator(spec, seed), train[columns], y_train, groups=train[GROUP_COLUMN],
        cv=GroupKFold(n_splits=training["cv_folds"]), method="predict_proba",
        n_jobs=training["n_jobs"],
    )[:, 1]  # fmt: skip
    threshold = best_threshold(y_train, out_of_fold, training["threshold_grid"])
    model = build_estimator(spec, seed).fit(train[columns], y_train)

    test_ids = set(dataset.iloc[test_index][GROUP_COLUMN])
    rows = np.array([i for i, s in enumerate(simulation.sites.site_id) if s in test_ids])
    inputs = _sites(hourly_inputs(simulation), rows)
    full = feature_arrays(inputs, config)
    days = review["cold_start"]["days"]
    n_hours = inputs.soil_moisture_pct.shape[1]
    first = sim_config["warmup_days"] * HOURS_PER_DAY
    last = n_hours - (max(days) + 1) * HOURS_PER_DAY - sim_config["label"]["horizon_h"]
    rng = np.random.default_rng(seed)
    cold_scores = {d: [] for d in days}
    full_scores = {d: [] for d in days}
    decisions = {d: [] for d in days}
    for _ in range(review["cold_start"]["repeats"]):
        install = rng.integers(first, last, rows.size)
        cold = feature_arrays(installed(inputs, install), config)
        for d in days:
            hour = install + d * HOURS_PER_DAY
            local = np.arange(rows.size)
            pick = {name: cold[name][local, hour] for name in columns}
            cold_scores[d].append(model.predict_proba(pd.DataFrame(pick))[:, 1])
            pick = {name: full[name][local, hour] for name in columns}
            full_scores[d].append(model.predict_proba(pd.DataFrame(pick))[:, 1])
            decisions[d].append(hour)
    limits = cold_limits(simulation.sites.variety, config)
    results: dict[str, Any] = {"threshold": threshold, "test_sites": len(rows), "by_days": {}}
    for d in days:
        hour = np.concatenate(decisions[d])
        site = np.tile(rows, review["cold_start"]["repeats"])
        labels = decision_labels(simulation, site, hour, sim_config["label"]["horizon_h"], limits)[
            TARGET
        ].to_numpy()
        results["by_days"][str(d)] = {
            "decisions": len(labels),
            "cold_start": _metrics(labels, np.concatenate(cold_scores[d]), threshold),
            "full_history": _metrics(labels, np.concatenate(full_scores[d]), threshold),
        }
    return results


def write(results: dict[str, Any], output_dir: Path) -> Path:
    """Guarda `cold_start.json` y `cold_start.md` en `output_dir/revision-modelos/`."""
    folder = output_dir / REPORT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cold_start.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = [
        "# Arranque en frío del modelo de riego",
        "",
        f"Umbral {results['threshold']}; {results['test_sites']} fincas de prueba.",
        "",
        "| Días desde la instalación | Decisiones | Positivos | AUC frío / completo "
        "| F1 frío / completo | Falsos riegos /1000 frío / completo "
        "| Probabilidad media frío / completo |",
        "|---|---|---|---|---|---|---|",
    ]
    for d, row in results["by_days"].items():
        cold, full = row["cold_start"], row["full_history"]
        lines.append(
            f"| {d} | {row['decisions']} | {cold['positive_share']:.1%} "
            f"| {cold['roc_auc']:.3f} / {full['roc_auc']:.3f} "
            f"| {cold['f1']:.3f} / {full['f1']:.3f} "
            f"| {cold['false_irrigations_per_1000']} / {full['false_irrigations_per_1000']} "
            f"| {cold['mean_probability']:.3f} / {full['mean_probability']:.3f} |"
        )
    (folder / "cold_start.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def main() -> None:
    """Corre la medición y la guarda junto a la revisión de modelos."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=load_task_config("irrigation")["random_state"])
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR / "irrigation")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with limit_cores(load_task_config("irrigation")["training"]["n_jobs"]):
        results = run(args.seed)
    logger.info("Arranque en frío en %s", write(results, args.reports_dir))


if __name__ == "__main__":
    main()
