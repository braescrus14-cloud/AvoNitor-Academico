"""¿Sirve «afinar» con pocos datos del piloto el modelo entrenado en simulación?

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_adaptation`

No hay etiquetas reales todavía, así que el piloto es un **banco de pruebas simulado**: fincas
nuevas con supuestos [PROVISIONAL] distintos a los del entrenamiento (sección `adaptation` de
`irrigation_review.yaml`). Se entrena el modelo de producción con el dataset v2, se lleva a ese
dominio y se compara, con 7, 30 y 90 días etiquetados de dos fincas:

- `as_is`: el modelo como está, con su umbral.
- `threshold`: solo se reajusta el umbral con los días etiquetados.
- `platt`: se recalibra la probabilidad (regresión logística sobre el logit) y el umbral.
- `warm_start`: se agregan árboles al Gradient Boosting entrenados con los días etiquetados.
- `pilot_only`: un Gradient Boosting entrenado solo con los días etiquetados.
- `mixed`: se reentrena con la simulación más el piloto, con más peso en el piloto.

Se mide en las mismas fincas desde el día siguiente (`same_farms`) y en las otras fincas del
piloto (`new_farms`). `target_oracle` es el techo: validación cruzada por finca con todas las
fincas del dominio nuevo. Escribe `ml/reports/irrigation/revision-modelos/adaptation.{json,md}`.
"""

import argparse
import copy
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.common.paths import REPORTS_DIR
from avonitor_ml.tasks.irrigation.evaluate import best_threshold, classification_metrics
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.review_models import REPORT_FOLDER, build_estimator
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset
from avonitor_ml.tasks.irrigation.train import GROUP_COLUMN, split_sites

logger = logging.getLogger(__name__)

PER_THOUSAND = 1000
EPSILON = 1e-6  # evita logit(0) y logit(1)
REPORTED = ("roc_auc", "f1", "precision", "recall")
TABLE_HEADER = (
    "| Días (filas / positivos) | Estrategia | Mismas fincas: AUC / F1 / falsos /1000 "
    "| Fincas nuevas: AUC / F1 / falsos /1000 |"
)


def shifted_simulation(sim_config: dict[str, Any], shift: dict[str, Any]) -> dict[str, Any]:
    """La configuración del simulador con los cambios de un dominio del piloto (`shifts`)."""
    shifted = copy.deepcopy(sim_config)
    if "depletion_fraction" in shift:
        shifted["label"]["depletion_fraction"] = shift["depletion_fraction"]
    if "soil" in shift:
        shifted["sensors"]["soil"].update(shift["soil"])
    if "management_weights" in shift:
        shifted["sites_profile"]["management_weights"] = shift["management_weights"]
    return shifted


def _logit(score: np.ndarray) -> np.ndarray:
    clipped = np.clip(score, EPSILON, 1 - EPSILON)
    return np.log(clipped / (1 - clipped))[:, None]


def _measure(frame: pd.DataFrame, score: np.ndarray, threshold: float) -> dict[str, Any]:
    y = frame[TARGET].to_numpy()
    metrics = classification_metrics(y, score >= threshold, score)
    result = {key: metrics.get(key) for key in REPORTED}
    result["false_irrigations_per_1000"] = round(
        metrics["confusion_matrix"]["false_positive"] / len(frame) * PER_THOUSAND, 1
    )
    result["threshold"] = threshold
    return result


def adapt(
    strategy: str,
    source: Any,
    source_train: pd.DataFrame,
    labeled: pd.DataFrame,
    columns: list[str],
    context: dict[str, Any],
) -> tuple[Any, float] | None:
    """Un predictor `score(frame)` y su umbral para la estrategia; `None` si no se puede."""
    grid, source_threshold = context["grid"], context["source_threshold"]
    y = labeled[TARGET].to_numpy()
    both_classes = y.min() != y.max()
    if strategy == "as_is":
        return (lambda f: source.predict_proba(f[columns])[:, 1]), source_threshold
    if not both_classes:
        return None
    if strategy == "threshold":
        score = source.predict_proba(labeled[columns])[:, 1]
        return (lambda f: source.predict_proba(f[columns])[:, 1]), best_threshold(y, score, grid)
    if strategy == "platt":
        calibrator = LogisticRegression().fit(
            _logit(source.predict_proba(labeled[columns])[:, 1]), y
        )

        def recalibrated(f: pd.DataFrame) -> np.ndarray:
            return calibrator.predict_proba(_logit(source.predict_proba(f[columns])[:, 1]))[:, 1]

        return recalibrated, best_threshold(y, recalibrated(labeled), grid)
    if strategy == "warm_start":
        tuned = copy.deepcopy(source).set_params(
            warm_start=True, early_stopping=False, max_iter=source.n_iter_ + context["trees"]
        )
        tuned.fit(labeled[columns], y)
    elif strategy == "pilot_only":
        tuned = clone(source).fit(labeled[columns], y)
    elif strategy == "mixed":
        both = pd.concat([source_train, labeled])
        weight = np.r_[np.ones(len(source_train)), np.full(len(labeled), context["weight"])]
        tuned = clone(source).fit(both[columns], both[TARGET], sample_weight=weight)
    else:
        raise ValueError(f"Estrategia desconocida: {strategy!r}")
    score = tuned.predict_proba(labeled[columns])[:, 1]
    return (lambda f: tuned.predict_proba(f[columns])[:, 1]), best_threshold(y, score, grid)


STRATEGIES = ("as_is", "threshold", "platt", "warm_start", "pilot_only", "mixed")


def run(seed: int) -> dict[str, Any]:
    """Entrena el modelo de simulación, arma el piloto y compara las estrategias."""
    config = load_task_config("irrigation")
    review = load_task_config("irrigation_review")
    adaptation = review["adaptation"]
    sim_config = load_task_config("irrigation_simulation")
    columns = [*config["features"], *config["temporal_features"]]
    training = config["training"]

    source_data, _ = build_dataset(sim_config, config, seed, sim_config["decision_rows"])
    train_index, _ = split_sites(source_data, training["test_sites_share"], seed)
    source_train = source_data.iloc[train_index]
    source_train = source_train[source_train["variety"] != training["holdout_variety"]]
    spec = review["candidates"]["gradient_boosting"]
    y_source = source_train[TARGET].to_numpy()
    out_of_fold = cross_val_predict(
        build_estimator(spec, seed), source_train[columns], y_source,
        groups=source_train[GROUP_COLUMN], cv=GroupKFold(n_splits=training["cv_folds"]),
        method="predict_proba", n_jobs=training["n_jobs"],
    )[:, 1]  # fmt: skip
    source = build_estimator(spec, seed).fit(source_train[columns], y_source)
    absolute = [c for c in columns if c not in adaptation["relative_features"]]
    absolute_oof = cross_val_predict(
        build_estimator(spec, seed), source_train[absolute], y_source,
        groups=source_train[GROUP_COLUMN], cv=GroupKFold(n_splits=training["cv_folds"]),
        method="predict_proba", n_jobs=training["n_jobs"],
    )[:, 1]  # fmt: skip
    absolute_model = build_estimator(spec, seed).fit(source_train[absolute], y_source)
    context = {
        "grid": training["threshold_grid"],
        "source_threshold": best_threshold(y_source, out_of_fold, training["threshold_grid"]),
        "trees": adaptation["warm_start_trees"],
        "weight": adaptation["pilot_weight"],
        "absolute": (
            absolute_model,
            absolute,
            best_threshold(y_source, absolute_oof, training["threshold_grid"]),
        ),
    }

    return {
        "source_threshold": context["source_threshold"],
        "shifts": {
            name: compare_on_shift(shift, source, source_train, columns, context, seed)
            for name, shift in adaptation["shifts"].items()
        },
    }


def compare_on_shift(
    shift: dict[str, Any],
    source: Any,
    source_train: pd.DataFrame,
    columns: list[str],
    context: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    """Arma el piloto de un dominio y compara las estrategias con 7, 30 y 90 días etiquetados."""
    config = load_task_config("irrigation")
    review = load_task_config("irrigation_review")
    adaptation = review["adaptation"]
    sim_config = shifted_simulation(load_task_config("irrigation_simulation"), shift)
    target, _ = build_dataset(
        sim_config, config, adaptation["seed"], adaptation["rows"], adaptation["sites"]
    )
    target = target.assign(time=pd.to_datetime(target["time"]))
    sites = sorted(target[GROUP_COLUMN].unique())
    pilot = [sites[i] for i in adaptation["pilot_sites"]]
    in_pilot = target[GROUP_COLUMN].isin(pilot)
    start = target[in_pilot].groupby(GROUP_COLUMN)["time"].transform("min")
    day = (target.loc[in_pilot, "time"] - start).dt.days
    spec = review["candidates"]["gradient_boosting"]
    results: dict[str, Any] = {
        "pilot_sites": pilot,
        "target_positive_share": round(float(target[TARGET].mean()), 4),
        "target_oracle": _oracle(target, columns, spec, config["training"], seed),
        "by_days": {},
    }
    model, absolute, threshold = context["absolute"]
    results["relative_check"] = {
        "with_relative": _measure(
            target, source.predict_proba(target[columns])[:, 1], context["source_threshold"]
        ),
        "without_relative": _measure(
            target, model.predict_proba(target[absolute])[:, 1], threshold
        ),
    }
    new_farms = target[~in_pilot]
    for days in adaptation["labeled_days"]:
        labeled = target[in_pilot][day < days]
        same_farms = target[in_pilot][day >= days + adaptation["gap_days"]]
        row: dict[str, Any] = {
            "labeled_rows": len(labeled),
            "labeled_positives": int(labeled[TARGET].sum()),
        }
        for strategy in STRATEGIES:
            adapted = adapt(strategy, source, source_train, labeled, columns, context)
            if adapted is None:
                row[strategy] = None
                continue
            score_of, threshold = adapted
            row[strategy] = {
                "same_farms": _measure(same_farms, score_of(same_farms), threshold),
                "new_farms": _measure(new_farms, score_of(new_farms), threshold),
            }
        results["by_days"][str(days)] = row
    return results


def _oracle(
    target: pd.DataFrame, columns: list[str], spec: dict, training: dict, seed: int
) -> dict[str, Any]:
    """Techo: Gradient Boosting con validación cruzada por finca dentro del dominio nuevo."""
    y = target[TARGET].to_numpy()
    score = cross_val_predict(
        build_estimator(spec, seed), target[columns], y, groups=target[GROUP_COLUMN],
        cv=GroupKFold(n_splits=training["cv_folds"]), method="predict_proba",
        n_jobs=training["n_jobs"],
    )[:, 1]  # fmt: skip
    return _measure(target, score, best_threshold(y, score, training["threshold_grid"]))


def write(results: dict[str, Any], output_dir: Path) -> Path:
    """Guarda `adaptation.json` y `adaptation.md` en `output_dir/revision-modelos/`."""
    folder = output_dir / REPORT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "adaptation.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = ["# Adaptación al piloto simulado", ""]
    lines.append(f"Umbral del modelo de simulación: {results['source_threshold']}")
    for name, shift in results["shifts"].items():
        oracle = shift["target_oracle"]
        lines += ["", f"## Dominio `{name}`", "", f"Fincas del piloto: {shift['pilot_sites']}; "
                  f"positivos: {shift['target_positive_share']:.1%}. Techo (VC por finca en el "
                  f"dominio): AUC {oracle['roc_auc']:.3f}, F1 {oracle['f1']:.3f}.", ""]  # fmt: skip
        check = shift["relative_check"]
        lines += [
            "Modelo de simulación sin ajustes en todas las fincas del dominio, con y sin las "
            f"features relativas: AUC {check['with_relative']['roc_auc']:.3f} / "
            f"{check['without_relative']['roc_auc']:.3f}, F1 {check['with_relative']['f1']:.3f} / "
            f"{check['without_relative']['f1']:.3f}.",
            "",
        ]
        lines += [TABLE_HEADER, "|---|---|---|---|"]
        for days, row in shift["by_days"].items():
            label = f"{days} ({row['labeled_rows']} / {row['labeled_positives']})"
            for strategy in STRATEGIES:
                lines.append(f"| {label} | `{strategy}` | {_cells(row[strategy])} |")
    (folder / "adaptation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder


def _cells(value: dict[str, Any] | None) -> str:
    if value is None:
        return "sin las dos clases | —"
    return " | ".join(
        f"{value[part]['roc_auc']:.3f} / {value[part]['f1']:.3f} / "
        f"{value[part]['false_irrigations_per_1000']}"
        for part in ("same_farms", "new_farms")
    )


def main() -> None:
    """Corre la comparación y la guarda junto a la revisión de modelos."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=load_task_config("irrigation")["random_state"])
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR / "irrigation")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with limit_cores(load_task_config("irrigation")["training"]["n_jobs"]):
        results = run(args.seed)
    logger.info("Adaptación en %s", write(results, args.reports_dir))


if __name__ == "__main__":
    main()
