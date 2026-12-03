"""Entrena y compara los modelos de riego, y exporta el mejor a `ml/models/irrigation/<versión>/`.

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.train`

1. Separa un 20 % de **fincas** para la prueba final: el modelo nunca las ve, como pasará con
   una finca nueva. Separar filas al azar inflaría las métricas, porque las horas seguidas de una
   misma finca se parecen mucho.
2. Para cada conjunto de features y cada candidato, busca hiperparámetros con validación cruzada
   agrupada por finca (AUC-ROC) y ajusta el umbral que maximiza F1 con las predicciones fuera de
   pliegue.
3. Mide todo en las fincas de prueba, junto a la regla R1-R6 y al firmware v1.5.
4. Exporta el mejor modelo **desplegable** según la validación cruzada (no según la prueba).
"""

import argparse
import json
import logging
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit, cross_val_predict

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.common.paths import DATA_DIR, MODELS_DIR, REPORTS_DIR
from avonitor_ml.tasks.irrigation.evaluate import (
    best_threshold,
    classification_metrics,
    feature_importance,
    metrics_by_slice,
)
from avonitor_ml.tasks.irrigation.hourly_features import feature_config
from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.models import (
    add_context_columns,
    build_candidate,
    feature_columns,
    parameter_grid,
)
from avonitor_ml.tasks.irrigation.report import write_report

logger = logging.getLogger(__name__)

BASELINES = ("rule_v1", "firmware_v15")
GROUP_COLUMN = "site_id"


def load_dataset(config: dict[str, Any], path: Path | None = None) -> pd.DataFrame:
    """Lee el dataset de entrenamiento y agrega las columnas del conjunto `context`."""
    path = path or DATA_DIR / "processed" / "irrigation" / f"{config['training']['dataset']}.csv.gz"
    if not path.exists():
        raise FileNotFoundError(
            f"Falta {path}. Ármelo con `uv run --package avonitor-ml python -m "
            "avonitor_ml.tasks.irrigation.simulated_dataset`"
        )
    return add_context_columns(pd.read_csv(path), config)


def split_sites(dataset: pd.DataFrame, share: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Índices de entrenamiento y de prueba, separando fincas completas."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=share, random_state=seed)
    return next(splitter.split(dataset, groups=dataset[GROUP_COLUMN]))


def fit_candidate(
    name: str,
    columns: list[str],
    train: pd.DataFrame,
    config: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    """Busca hiperparámetros, ajusta el umbral y devuelve el modelo reentrenado con todo `train`."""
    training = config["training"]
    estimator, prefix = build_candidate(name, seed)
    folds = GroupKFold(n_splits=training["cv_folds"])
    search = GridSearchCV(
        estimator,
        parameter_grid(name, training, prefix),
        scoring=training["selection_metric"],
        cv=folds,
        n_jobs=training["n_jobs"],
    )
    features, target, groups = train[columns], train[TARGET], train[GROUP_COLUMN]
    search.fit(features, target, groups=groups)
    out_of_fold = cross_val_predict(
        clone(search.best_estimator_),
        features,
        target,
        groups=groups,
        cv=folds,
        method="predict_proba",
        n_jobs=training["n_jobs"],
    )[:, 1]
    threshold = best_threshold(target.to_numpy(), out_of_fold, training["threshold_grid"])
    return {
        "model": search.best_estimator_,
        "params": search.best_params_,
        "cv_score": round(float(search.best_score_), 4),
        "threshold": threshold,
        "cv_metrics": classification_metrics(
            target.to_numpy(), out_of_fold >= threshold, out_of_fold
        ),
    }


def run_training(dataset: pd.DataFrame, config: dict[str, Any], seed: int) -> dict[str, Any]:
    """Entrena todos los candidatos y los mide en las fincas de prueba."""
    training = config["training"]
    train_index, test_index = split_sites(dataset, training["test_sites_share"], seed)
    train, test = dataset.iloc[train_index], dataset.iloc[test_index]
    holdout = training.get("holdout_variety")
    if holdout:
        # Sus fincas de entrenamiento se descartan: mide si el modelo sirve con una variedad nueva.
        train = train[train["variety"] != holdout]
    y_test = test[TARGET].to_numpy()
    results: dict[str, Any] = {}
    predictions = {name: test[name].to_numpy() for name in BASELINES}
    for feature_set in training["feature_sets"]:
        columns = feature_columns(feature_set, config)
        for name in training["candidates"]:
            key = f"{name}/{feature_set}"
            logger.info("Entrenando %s con %d features", key, len(columns))
            fitted = fit_candidate(name, columns, train, config, seed)
            score = fitted["model"].predict_proba(test[columns])[:, 1]
            predictions[key] = (score >= fitted["threshold"]).astype(int)
            results[key] = {
                **{k: v for k, v in fitted.items() if k != "model"},
                "feature_set": feature_set,
                "features": columns,
                "test_metrics": classification_metrics(y_test, predictions[key], score),
                "_model": fitted["model"],
            }
    baselines = {name: classification_metrics(y_test, test[name].to_numpy()) for name in BASELINES}
    return {
        "results": results,
        "baselines": baselines,
        "predictions": predictions,
        "train_sites": sorted(train[GROUP_COLUMN].unique()),
        "test_sites": sorted(test[GROUP_COLUMN].unique()),
        "test": test,
    }


def choose_model(results: dict[str, Any], deployable: list[str]) -> str:
    """Candidato desplegable con mejor puntaje de validación cruzada."""
    allowed = {key: value for key, value in results.items() if value["feature_set"] in deployable}
    return max(allowed, key=lambda key: allowed[key]["cv_score"])


def _git_commit() -> str:
    """Commit con que se entrena, o `desconocido` fuera de un repositorio."""
    try:
        output = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError) as error:
        logger.warning("No se pudo leer el commit: %s", error)
        return "desconocido"
    return output.stdout.strip()


def export_model(
    key: str,
    result: dict[str, Any],
    config: dict[str, Any],
    dataset_summary: dict[str, Any],
    output_dir: Path,
) -> Path:
    """Guarda `model.joblib` y `metadata.json` en `output_dir/<model_version>/`."""
    version_dir = output_dir / config["training"]["model_version"]
    version_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(result["_model"], version_dir / "model.joblib")
    metadata = {
        "model_version": config["training"]["model_version"],
        "candidate": key,
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": _git_commit(),
        "scikit_learn": sklearn.__version__,
        "features": result["features"],
        # Lo que necesita la inferencia para calcular las features sin leer `ml/configs`.
        "feature_config": feature_config(config),
        "threshold": result["threshold"],
        "params": result["params"],
        "cv_metrics": result["cv_metrics"],
        "test_metrics": result["test_metrics"],
        "dataset": dataset_summary,
    }
    write_metadata(version_dir / "metadata.json", metadata)
    return version_dir


def write_metadata(path: Path, metadata: dict[str, Any]) -> None:
    """Escribe `metadata.json` con el formato de siempre (sangría de 2 y UTF-8)."""
    path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )


def main() -> None:
    """Entrena, compara, exporta el mejor modelo y escribe el informe."""
    config = load_task_config("irrigation")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=config["random_state"])
    parser.add_argument("--models-dir", type=Path, default=MODELS_DIR / "irrigation")
    parser.add_argument("--reports-dir", type=Path, default=REPORTS_DIR / "irrigation")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    with limit_cores(config["training"]["n_jobs"]):
        _train_and_export(config, args)


def _train_and_export(config: dict[str, Any], args: argparse.Namespace) -> None:
    """Entrena con los argumentos de `main`, exporta el modelo elegido y escribe el informe."""
    dataset = load_dataset(config, args.dataset)
    run = run_training(dataset, config, args.seed)
    chosen = choose_model(run["results"], config["training"]["deployable_feature_sets"])
    model = run["results"][chosen]
    run["slices"] = metrics_by_slice(
        run["test"],
        {name: run["predictions"][name] for name in (*BASELINES, chosen)},
    )
    sample = run["test"].sample(
        min(config["training"]["importance_rows"], len(run["test"])), random_state=args.seed
    )
    run["importance"] = feature_importance(
        model["_model"],
        sample[model["features"]],
        sample[TARGET],
        config["training"]["importance_repeats"],
        args.seed,
        config["training"]["n_jobs"],
    )
    summary = {
        "rows": len(dataset),
        "sites": int(dataset[GROUP_COLUMN].nunique()),
        "positive_share": round(float(dataset[TARGET].mean()), 4),
    }
    path = export_model(chosen, model, config, summary, args.models_dir)
    report_dir = write_report(run, chosen, config, summary, args.reports_dir)
    logger.info("Modelo %s exportado en %s; informe en %s", chosen, path, report_dir)


if __name__ == "__main__":
    main()
