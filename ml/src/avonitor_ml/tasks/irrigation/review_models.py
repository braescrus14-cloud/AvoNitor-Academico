"""Compara alternativas al modelo de riego con el mismo protocolo de `train.py`.

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_models`

Mismo dataset v2 (semilla 42), mismas 12 fincas de prueba, Booth 8 fuera del entrenamiento,
validación cruzada agrupada por finca (5 pliegues) y umbral que maximiza F1 fuera de pliegue.
Además de las métricas de `train.py` mide la calibración (ECE), los falsos riegos y los riegos
perdidos, un intervalo de confianza por fincas, la latencia de una fila y el tamaño.

Después revisa el protocolo con el modelo actual: separando municipios y años en lugar de fincas,
y cuánto de la etiqueta es «ya está en estrés» frente a «entrará en estrés».
Escribe `ml/reports/irrigation/revision-modelos/` (`review.json` y `review.md`).
"""

import argparse
import json
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.common.paths import REPORTS_DIR
from avonitor_ml.tasks.irrigation.evaluate import best_threshold, classification_metrics
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.review_metrics import (
    calibration_error,
    farm_bootstrap,
    model_size_bytes,
    sequence_window,
    single_row_latency_ms,
)
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset
from avonitor_ml.tasks.irrigation.train import GROUP_COLUMN, split_sites

logger = logging.getLogger(__name__)

REPORT_FOLDER = "revision-modelos"
PER_THOUSAND = 1000
# Contexto que reciben los modelos de la ventana cruda: no es una feature de ventana.
SEQUENCE_CONTEXT = (
    "hour_sin", "hour_cos", "season_sin", "season_cos", "race_antillana_share",
    "race_guatemalteca_share", "race_mexicana_share", "variety_cold_block_c",
)  # fmt: skip
LOGISTIC_MAX_ITER = 2000


def build_estimator(spec: dict[str, Any], seed: int) -> ClassifierMixin:
    """El estimador de un candidato de `irrigation_review.yaml`."""
    params = dict(spec["params"])
    kind = spec["kind"]
    if kind == "hgb":
        return HistGradientBoostingClassifier(random_state=seed, **params)
    if kind == "tree":
        return DecisionTreeClassifier(random_state=seed, **params)
    impute = SimpleImputer(strategy="median", add_indicator=True)
    if kind == "logistic":
        model = LogisticRegression(max_iter=LOGISTIC_MAX_ITER, **params)
    elif kind == "mlp":
        params["hidden_layer_sizes"] = tuple(params["hidden_layer_sizes"])
        model = MLPClassifier(random_state=seed, **params)
    else:
        raise ValueError(f"Tipo de candidato desconocido: {kind!r}")
    return Pipeline([("impute", impute), ("scale", StandardScaler()), ("model", model)])


def candidate_columns(spec: dict[str, Any], config: dict[str, Any], sequence: list[str]) -> list:
    """Columnas del candidato: las 38 de producción, la ventana cruda o ambas."""
    temporal = [*config["features"], *config["temporal_features"]]
    return {
        "temporal": temporal,
        "temporal+sequence": [*temporal, *sequence],
        "sequence": [*config["features"], *SEQUENCE_CONTEXT, *sequence],
    }[spec["features"]]


def evaluate_candidate(
    spec: dict[str, Any],
    columns: list[str],
    train: pd.DataFrame,
    test: pd.DataFrame,
    config: dict[str, Any],
    review: dict[str, Any],
    seed: int,
) -> tuple[dict[str, Any], ClassifierMixin, np.ndarray]:
    """Métricas fuera de pliegue y en las fincas de prueba, calibración, latencia y tamaño."""
    training = config["training"]
    folds = GroupKFold(n_splits=training["cv_folds"])
    y_train, y_test = train[TARGET].to_numpy(), test[TARGET].to_numpy()
    out_of_fold = cross_val_predict(
        build_estimator(spec, seed), train[columns], y_train, groups=train[GROUP_COLUMN],
        cv=folds, method="predict_proba", n_jobs=training["n_jobs"],
    )[:, 1]  # fmt: skip
    threshold = best_threshold(y_train, out_of_fold, training["threshold_grid"])
    model = build_estimator(spec, seed)
    started = time.perf_counter()
    model.fit(train[columns], y_train)
    fit_s = time.perf_counter() - started
    score = model.predict_proba(test[columns])[:, 1]
    test_metrics = classification_metrics(y_test, score >= threshold, score)
    matrix = test_metrics["confusion_matrix"]
    result = {
        "features": len(columns),
        "threshold": threshold,
        "cv": classification_metrics(y_train, out_of_fold >= threshold, out_of_fold),
        "test": test_metrics,
        "test_ece": calibration_error(y_test, score, review["calibration_bins"]),
        "false_irrigations_per_1000": round(matrix["false_positive"] / len(test) * PER_THOUSAND, 1),
        "missed_irrigations_per_1000": round(
            matrix["false_negative"] / len(test) * PER_THOUSAND, 1
        ),
        "test_ci": farm_bootstrap(
            test[GROUP_COLUMN].to_numpy(), y_test, score, threshold, review["bootstrap"], seed
        ),
        "fit_s": round(fit_s, 1),
        "latency": single_row_latency_ms(model, test[columns].iloc[[0]], review["latency"]),
        "size_bytes": model_size_bytes(model),
    }
    return result, model, score


def group_checks(
    dataset: pd.DataFrame, columns: list[str], config: dict[str, Any], review: dict, seed: int
) -> dict[str, Any]:
    """El modelo actual con validación cruzada que separa fincas, municipios o años."""
    spec = review["candidates"]["gradient_boosting"]
    frame = dataset.assign(year=pd.to_datetime(dataset["time"]).dt.year)
    target = frame[TARGET].to_numpy()
    results = {}
    for group in review["group_checks"]:
        score = cross_val_predict(
            build_estimator(spec, seed), frame[columns], target, groups=frame[group],
            cv=GroupKFold(n_splits=config["training"]["cv_folds"]), method="predict_proba",
            n_jobs=config["training"]["n_jobs"],
        )[:, 1]  # fmt: skip
        threshold = best_threshold(target, score, config["training"]["threshold_grid"])
        metrics = classification_metrics(target, score >= threshold, score)
        results[group] = {
            "groups": int(frame[group].nunique()),
            "threshold": threshold,
            **{key: metrics[key] for key in ("f1", "roc_auc", "average_precision")},
        }
    return results


def label_checks(test: pd.DataFrame, score: np.ndarray, threshold: float) -> dict[str, Any]:
    """Cuánto de la etiqueta es estrés actual y qué tan bien anticipa el modelo el futuro."""
    y = test[TARGET].to_numpy()
    now = (y == 1) & (test["hours_to_stress"].to_numpy() == 0)
    later = (y == 1) & ~now
    predicted = score >= threshold
    not_now = ~now
    return {
        "positives": int(y.sum()),
        "already_stressed_share": round(float(now.sum() / y.sum()), 3),
        "recall_already_stressed": round(float(predicted[now].mean()), 3),
        "recall_stress_within_24h": round(float(predicted[later].mean()), 3),
        # Solo filas sin estrés actual: ¿ordena bien quién entrará en estrés?
        "roc_auc_forecast_only": round(float(roc_auc_score(y[not_now], score[not_now])), 3),
        # Techo de un «sensor perfecto»: el agotamiento real del suelo como puntaje.
        "roc_auc_true_depletion": round(float(roc_auc_score(y, test["depletion_share"])), 3),
    }


def per_farm(test: pd.DataFrame, score: np.ndarray, threshold: float) -> dict[str, Any]:
    """AUC-ROC y F1 de cada finca de prueba: cuánto cambia el modelo de una finca a otra."""
    rows = {}
    for farm, index in test.groupby(GROUP_COLUMN).indices.items():
        y = test[TARGET].to_numpy()[index]
        metrics = classification_metrics(y, score[index] >= threshold, score[index])
        rows[farm] = {
            "positive_share": round(float(y.mean()), 3),
            "roc_auc": metrics.get("roc_auc"),
            "f1": metrics["f1"],
        }
    return rows


def threshold_tradeoff(y: np.ndarray, score: np.ndarray, thresholds: list[float]) -> dict:
    """Falsos riegos y riegos perdidos por cada 1000 decisiones con varios umbrales."""
    rows = {}
    for threshold in thresholds:
        metrics = classification_metrics(y, score >= threshold)
        matrix = metrics["confusion_matrix"]
        rows[str(threshold)] = {
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1": metrics["f1"],
            "false_irrigations_per_1000": round(
                matrix["false_positive"] / y.size * PER_THOUSAND, 1
            ),
            "missed_irrigations_per_1000": round(
                matrix["false_negative"] / y.size * PER_THOUSAND, 1
            ),
        }
    return rows


def run(seed: int) -> dict[str, Any]:
    """Arma el dataset, compara los candidatos y revisa el protocolo."""
    config = load_task_config("irrigation")
    review = load_task_config("irrigation_review")
    sim_config = load_task_config("irrigation_simulation")
    dataset, simulation = build_dataset(sim_config, config, seed, sim_config["decision_rows"])
    window = sequence_window(dataset, simulation, **review["sequence_window"])
    dataset = pd.concat([dataset, window], axis=1)
    train_index, test_index = split_sites(dataset, config["training"]["test_sites_share"], seed)
    train, test = dataset.iloc[train_index], dataset.iloc[test_index]
    train = train[train["variety"] != config["training"]["holdout_variety"]]
    results, scores, rules = {}, {}, ""
    for name, spec in review["candidates"].items():
        columns = candidate_columns(spec, config, list(window.columns))
        logger.info("Evaluando %s con %d columnas", name, len(columns))
        results[name], model, scores[name] = evaluate_candidate(
            spec, columns, train, test, config, review, seed
        )
        if name == "decision_tree_depth4":
            rules = export_text(model, feature_names=columns, decimals=1)
    temporal = [*config["features"], *config["temporal_features"]]
    holdout_free = dataset[dataset["variety"] != config["training"]["holdout_variety"]]
    return {
        "dataset": {"rows": len(dataset), "sites": int(dataset[GROUP_COLUMN].nunique())},
        "test_sites": sorted(test[GROUP_COLUMN].unique()),
        "candidates": results,
        "group_checks": group_checks(holdout_free, temporal, config, review, seed),
        "threshold_tradeoff": threshold_tradeoff(
            test[TARGET].to_numpy(), scores["gradient_boosting"], review["tradeoff_thresholds"]
        ),
        "per_farm": per_farm(
            test, scores["gradient_boosting"], results["gradient_boosting"]["threshold"]
        ),
        "label_checks": label_checks(
            test, scores["gradient_boosting"], results["gradient_boosting"]["threshold"]
        ),
        "tree_depth4_rules": rules,
    }


def _candidate_rows(candidates: dict[str, Any]) -> list[str]:
    lines = [
        "| Candidato | Features | AUC (VC) | F1 (VC) | Umbral | F1 prueba [IC 95 %] "
        "| AUC prueba [IC 95 %] | AUC-PR | Brier | ECE | Falsos riegos /1000 "
        "| Riegos perdidos /1000 | Latencia p50 (ms) | Tamaño (KB) | Ajuste (s) |",
        "|" + "---|" * 15,
    ]
    for name, r in candidates.items():
        test, ci = r["test"], r["test_ci"]
        lines.append(
            f"| `{name}` | {r['features']} | {r['cv']['roc_auc']:.3f} | {r['cv']['f1']:.3f} "
            f"| {r['threshold']:.2f} | {test['f1']:.3f} [{ci['f1'][0]:.2f}-{ci['f1'][1]:.2f}] "
            f"| {test['roc_auc']:.3f} [{ci['roc_auc'][0]:.2f}-{ci['roc_auc'][1]:.2f}] "
            f"| {test['average_precision']:.3f} | {test['brier']:.3f} | {r['test_ece']:.3f} "
            f"| {r['false_irrigations_per_1000']} | {r['missed_irrigations_per_1000']} "
            f"| {r['latency']['p50_ms']:.2f} | {r['size_bytes'] / 1024:.0f} | {r['fit_s']} |"
        )
    return lines


def write(results: dict[str, Any], output_dir: Path) -> Path:
    """Guarda `review.json` y `review.md` en `output_dir/revision-modelos/`."""
    folder = output_dir / REPORT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "review.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    lines = ["# Revisión de modelos de riego", "", "## Candidatos (mismo protocolo de train.py)"]
    lines += ["", *_candidate_rows(results["candidates"]), "", "## Otros grupos de validación", ""]
    lines += ["| Grupo | Grupos | F1 | AUC-ROC | AUC-PR |", "|---|---|---|---|---|"]
    for group, r in results["group_checks"].items():
        lines.append(
            f"| {group} | {r['groups']} | {r['f1']:.3f} | {r['roc_auc']:.3f} "
            f"| {r['average_precision']:.3f} |"
        )
    lines += ["", "## Umbral de `gradient_boosting` en las fincas de prueba", ""]
    lines += ["| Umbral | Precisión | Sensibilidad | F1 | Falsos riegos /1000 "
              "| Riegos perdidos /1000 |", "|---|---|---|---|---|---|"]  # fmt: skip
    for threshold, r in results["threshold_tradeoff"].items():
        lines.append(
            f"| {threshold} | {r['precision']:.3f} | {r['recall']:.3f} | {r['f1']:.3f} "
            f"| {r['false_irrigations_per_1000']} | {r['missed_irrigations_per_1000']} |"
        )
    lines += ["", "## Por finca de prueba (`gradient_boosting`)", ""]
    lines += ["| Finca | Positivos | AUC-ROC | F1 |", "|---|---|---|---|"]
    for farm, r in results["per_farm"].items():
        auc = "—" if r["roc_auc"] is None else f"{r['roc_auc']:.3f}"
        lines.append(f"| {farm} | {r['positive_share']:.1%} | {auc} | {r['f1']:.3f} |")
    lines += ["", "## Etiqueta", "", "| Medida | Valor |", "|---|---|"]
    lines += [f"| {key} | {value} |" for key, value in results["label_checks"].items()]
    lines += ["", "## Árbol de profundidad 4", "", "```", results["tree_depth4_rules"], "```", ""]
    (folder / "review.md").write_text("\n".join(lines), encoding="utf-8")
    return folder


def main() -> None:
    """Corre la revisión y la guarda en `ml/reports/irrigation/revision-modelos/`."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=load_task_config("irrigation")["random_state"])
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR / "irrigation")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with limit_cores(load_task_config("irrigation")["training"]["n_jobs"]):
        results = run(args.seed)
    logger.info("Revisión en %s", write(results, args.reports_dir))


if __name__ == "__main__":
    main()
