"""Piezas comunes de la revisión del modelo de riego (`docs/ml/revision-modelo-riego.md`).

- `sequence_window`: la ventana cruda de las últimas horas de cada decisión, para los modelos que
  aprenden de la secuencia en lugar de las features de ventana.
- `calibration_error`: si la probabilidad del modelo se puede leer como probabilidad (ECE).
- `farm_bootstrap`: intervalo de confianza remuestreando fincas, no filas (las horas de una finca
  no son independientes).
- `single_row_latency_ms` y `model_size_bytes`: lo que cuesta servir el modelo.
"""

import io
import time
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import ClassifierMixin
from sklearn.metrics import f1_score, roc_auc_score

from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation

# Lecturas del nodo: el valor de la hora `h − k` (incluida la de decisión, k = 0).
SENSOR_SERIES = ("soil_moisture_pct", "air_temperature_c", "air_humidity_pct")
# Lluvia, ET0 y riego: suma de cada bloque de horas **anteriores** a `h`, como las features de
# `hourly_features.py` (la lluvia y el riego de la hora `h` pasan después de la lectura).
SUM_SERIES = ("rain_mm", "et0_mm", "irrigated")
MILLISECONDS = 1000.0


def _hourly_arrays(simulation: Simulation) -> dict[str, np.ndarray]:
    """Las series `(fincas, horas)` que vería el core, como en `simulation/features.py`."""
    return {
        "soil_moisture_pct": simulation.observed["soil_moisture_pct"],
        "air_temperature_c": simulation.observed["air_temperature_c"],
        "air_humidity_pct": simulation.observed["air_humidity_pct"],
        "rain_mm": np.nan_to_num(simulation.weather.grid_rain_mm),
        "et0_mm": np.nan_to_num(simulation.forecast.et0_mm_h),
        "irrigated": (simulation.irrigation_mm > 0).astype(float),
    }


def decision_index(dataset: pd.DataFrame, simulation: Simulation) -> tuple[np.ndarray, np.ndarray]:
    """Finca y hora de la simulación de cada fila del dataset (por `site_id` y `time`)."""
    site_position = {site: index for index, site in enumerate(simulation.sites.site_id)}
    sites = dataset["site_id"].map(site_position).to_numpy()
    hours = np.empty(len(dataset), dtype=int)
    times = pd.to_datetime(dataset["time"]).to_numpy()
    for site in np.unique(sites):
        rows = np.flatnonzero(sites == site)
        hours[rows] = np.searchsorted(simulation.weather.timestamps[site], times[rows])
    return sites, hours


def sequence_window(
    dataset: pd.DataFrame, simulation: Simulation, hours: int, step_h: int
) -> pd.DataFrame:
    """Ventana cruda de `hours` horas de cada decisión, una columna por serie y bloque.

    `seq_<serie>_<k>h`: para las lecturas, el valor de la hora `h − k`; para la lluvia, la ET0 y
    el riego, la suma de las horas `h − k − step_h … h − k − 1`. Nada mira después de `h`.
    """
    sites, decision_hours = decision_index(dataset, simulation)
    if decision_hours.min() < hours + step_h:
        raise ValueError("Hay decisiones sin la historia que pide la ventana")
    arrays = _hourly_arrays(simulation)
    lags = np.arange(0, hours, step_h)
    columns: dict[str, np.ndarray] = {}
    for name in SENSOR_SERIES:
        values = arrays[name]
        for lag in lags:
            columns[f"seq_{name}_{lag}h"] = values[sites, decision_hours - lag]
    for name in SUM_SERIES:
        cumulative = np.cumsum(arrays[name], axis=1)
        for lag in lags:
            end = decision_hours - lag - 1
            start = end - step_h
            columns[f"seq_{name}_{lag}h"] = cumulative[sites, end] - cumulative[sites, start]
    return pd.DataFrame(columns, index=dataset.index)


def calibration_error(y_true: np.ndarray, y_score: np.ndarray, bins: int) -> float:
    """ECE: diferencia media, ponderada por filas, entre la probabilidad y la frecuencia real."""
    edges = np.linspace(0.0, 1.0, bins + 1)
    which = np.clip(np.digitize(y_score, edges[1:-1]), 0, bins - 1)
    error = 0.0
    for b in range(bins):
        mask = which == b
        if mask.any():
            error += mask.mean() * abs(y_score[mask].mean() - y_true[mask].mean())
    return round(float(error), 4)


def farm_bootstrap(
    groups: np.ndarray,
    y_true: np.ndarray,
    y_score: np.ndarray,
    threshold: float,
    settings: dict[str, Any],
    seed: int,
) -> dict[str, list[float]]:
    """Intervalo de confianza de F1 y AUC-ROC remuestreando fincas completas con reemplazo."""
    rng = np.random.default_rng(seed)
    farms = np.unique(groups)
    rows_of = {farm: np.flatnonzero(groups == farm) for farm in farms}
    f1s, aucs = [], []
    for _ in range(settings["repeats"]):
        rows = np.concatenate([rows_of[farm] for farm in rng.choice(farms, farms.size)])
        truth = y_true[rows]
        if truth.min() == truth.max():
            continue
        f1s.append(f1_score(truth, y_score[rows] >= threshold))
        aucs.append(roc_auc_score(truth, y_score[rows]))
    tail = (1 - settings["confidence"]) / 2 * 100
    return {
        "f1": [round(float(v), 3) for v in np.percentile(f1s, [tail, 100 - tail])],
        "roc_auc": [round(float(v), 3) for v in np.percentile(aucs, [tail, 100 - tail])],
    }


def single_row_latency_ms(
    model: ClassifierMixin, row: pd.DataFrame, settings: dict[str, Any]
) -> dict[str, float]:
    """Mediana y percentil 95 de `predict_proba` con una fila, como la inferencia por nodo."""
    for _ in range(settings["warmup"]):
        model.predict_proba(row)
    times = []
    for _ in range(settings["repeats"]):
        start = time.perf_counter()
        model.predict_proba(row)
        times.append((time.perf_counter() - start) * MILLISECONDS)
    return {
        "p50_ms": round(float(np.median(times)), 3),
        "p95_ms": round(float(np.percentile(times, 95)), 3),
    }


def model_size_bytes(model: ClassifierMixin) -> int:
    """Bytes de `model.joblib` si se exportara (sin compresión, como `train.export_model`)."""
    buffer = io.BytesIO()
    joblib.dump(model, buffer)
    return buffer.getbuffer().nbytes
