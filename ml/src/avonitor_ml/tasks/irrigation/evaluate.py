"""Métricas del modelo de riego: las del FDC y las que hacen falta para defenderlo.

- FDC y RNF-01/02: exactitud, precisión, sensibilidad (recall), F1 y matriz de confusión.
- AUC-ROC y AUC-PR: qué tan bien ordena el modelo, sin depender del umbral.
- Brier: si la probabilidad que da el modelo se puede creer.
- Por escenario (sequía, El Niño, sonda suelta, cerca del río…): dónde falla y dónde no.
- Importancia por permutación: qué features usa de verdad el modelo.
"""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from avonitor_ml.tasks.irrigation.labeling import TARGET

DECIMALS = 4
MIN_SLICE_ROWS = 50
SLICE_COLUMNS = (
    "variety",
    "soil_texture",
    "management",
    "dht_type",
    "enso_phase",
    "near_water",
    "drought",
    "heatwave",
    "frost",
    "soil_stuck",
    "soil_disconnected",
    "node_offline",
    "pump_failure",
)


def classification_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, y_score: np.ndarray | None = None
) -> dict[str, Any]:
    """Métricas de clasificación; las de probabilidad solo si hay `y_score`."""
    true_negative, false_positive, false_negative, true_positive = confusion_matrix(
        y_true, y_pred, labels=[0, 1]
    ).ravel()
    metrics: dict[str, Any] = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
    }
    has_both_classes = len(np.unique(y_true)) == 2
    if y_score is not None and has_both_classes:
        metrics |= {
            "roc_auc": roc_auc_score(y_true, y_score),
            "average_precision": average_precision_score(y_true, y_score),
            "brier": brier_score_loss(y_true, y_score),
        }
    rounded = {name: round(float(value), DECIMALS) for name, value in metrics.items()}
    rounded["confusion_matrix"] = {
        "true_negative": int(true_negative),
        "false_positive": int(false_positive),
        "false_negative": int(false_negative),
        "true_positive": int(true_positive),
    }
    return rounded


def best_threshold(y_true: np.ndarray, y_score: np.ndarray, grid: list[float]) -> float:
    """Umbral de probabilidad que maximiza F1 (`grid` = [inicio, fin, paso])."""
    start, stop, step = grid
    candidates = np.arange(start, stop + step / 2, step)
    scores = [f1_score(y_true, y_score >= threshold, zero_division=0) for threshold in candidates]
    return round(float(candidates[int(np.argmax(scores))]), 2)


def metrics_by_slice(
    frame: pd.DataFrame, predictions: dict[str, np.ndarray]
) -> dict[str, dict[str, dict[str, float]]]:
    """Exactitud y F1 de cada predictor en cada valor de las columnas de escenario."""
    result: dict[str, dict[str, dict[str, float]]] = {}
    y_true = frame[TARGET].to_numpy()
    for column in SLICE_COLUMNS:
        if column not in frame:
            continue
        for value, index in frame.groupby(column).indices.items():
            if len(index) < MIN_SLICE_ROWS:
                continue
            key = f"{column}={value}"
            result[key] = {
                "rows": int(len(index)),
                "positive_share": round(float(y_true[index].mean()), DECIMALS),
            }
            for name, predicted in predictions.items():
                result[key][f"{name}_accuracy"] = round(
                    float(accuracy_score(y_true[index], predicted[index])), DECIMALS
                )
                result[key][f"{name}_f1"] = round(
                    float(f1_score(y_true[index], predicted[index], zero_division=0)), DECIMALS
                )
    return result


def feature_importance(
    model: ClassifierMixin,
    features: pd.DataFrame,
    target: pd.Series,
    repeats: int,
    seed: int,
    n_jobs: int,
) -> dict[str, float]:
    """Cuánto cae el AUC al barajar cada feature, de mayor a menor, en `n_jobs` procesos."""
    result = permutation_importance(
        model,
        features,
        target,
        scoring="roc_auc",
        n_repeats=repeats,
        random_state=seed,
        n_jobs=n_jobs,
    )
    importance = pd.Series(result.importances_mean, index=features.columns)
    return importance.sort_values(ascending=False).round(DECIMALS).to_dict()
