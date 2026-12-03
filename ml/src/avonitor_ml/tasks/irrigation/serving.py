"""Puesta en producción del modelo de riego: features de la última hora de un nodo y predicción.

Es la referencia que debe reproducir el servicio que decide el riego: con la serie horaria cruda
de UN nodo (lo que el core lee de `telemetry_readings`, `weather_records` e
`irrigation_commands`) calcula las mismas features que vio el modelo al entrenar, con la misma
función (`hourly_features.feature_arrays`), y predice con `model.joblib` y el umbral de
`metadata.json`. La semántica de cada columna está en `HourlyInputs` y en
`docs/ml/modelos.md`, sección 7.1.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import ClassifierMixin

from avonitor_ml.tasks.irrigation.hourly_features import (
    MIN_HISTORY_H,
    HourlyInputs,
    feature_arrays,
)

logger = logging.getLogger(__name__)

LOCAL_TIMEZONE = "America/Bogota"  # la hora de `hour_*` y `season_*` es la local del nodo
HOUR = pd.Timedelta(hours=1)
NUMERIC_COLUMNS = (
    "soil_moisture_pct",
    "air_temperature_c",
    "air_humidity_pct",
    "light_detected",
    "rain_mm",
    "et0_mm",
    "forecast_24h_mm",
    "precipitation_probability_pct",
)
FLAG_COLUMNS = ("weather_missing", "irrigated")
# Una hora que no está en la serie no tuvo clima válido ni riego registrado.
MISSING_HOUR_FLAGS = {"weather_missing": True, "irrigated": False}


def _local_hours(index: pd.Index) -> pd.DatetimeIndex:
    """Índice en hora local de Colombia sin zona; uno con zona (p. ej. UTC) se convierte."""
    hours = pd.DatetimeIndex(index)
    if hours.tz is not None:
        hours = hours.tz_convert(LOCAL_TIMEZONE).tz_localize(None)
    if not (hours == hours.floor("h")).all():
        raise ValueError("La serie debe estar indexada por horas en punto (HH:00).")
    if hours.has_duplicates:
        raise ValueError("La serie tiene horas repetidas; agrégalas antes (una fila por hora).")
    return hours


def hourly_inputs(series: pd.DataFrame, variety: str) -> HourlyInputs:
    """Convierte la serie horaria de un nodo en `HourlyInputs` de un sitio.

    `series` va indexada por hora (local sin zona, o con zona y se convierte) y trae las
    columnas de `NUMERIC_COLUMNS` y `FLAG_COLUMNS`. Las horas que falten entre la primera y la
    última se agregan con `NaN` (y sin clima ni riego), como las ve el modelo al entrenar.
    """
    missing = [c for c in (*NUMERIC_COLUMNS, *FLAG_COLUMNS) if c not in series.columns]
    if missing:
        raise ValueError(f"A la serie del nodo le faltan columnas: {missing}")
    frame = series.set_axis(_local_hours(series.index)).sort_index()
    frame = frame.reindex(pd.date_range(frame.index[0], frame.index[-1], freq=HOUR))
    for column, value in MISSING_HOUR_FLAGS.items():
        frame[column] = frame[column].astype("boolean").fillna(value).astype(bool)

    def row(column: str) -> np.ndarray:
        return frame[column].to_numpy(dtype=float)[None, :]

    return HourlyInputs(
        timestamps=frame.index.to_numpy()[None, :],
        **{column: row(column) for column in NUMERIC_COLUMNS},
        weather_missing=frame["weather_missing"].to_numpy()[None, :],
        irrigated=frame["irrigated"].to_numpy()[None, :],
        variety=[variety],
    )


def latest_features(
    series: pd.DataFrame, variety: str, irrigation_config: dict[str, Any]
) -> dict[str, float]:
    """Las features de la **última hora** de la serie, en el orden de `irrigation.yaml`.

    Hacen falta al menos `MIN_HISTORY_H` horas (30 días y una hora) para que las de ventana sean
    las mismas que con toda la historia; con menos se calculan igual y las de 30 días pueden
    quedar `NaN` (piden la mitad de las lecturas de su ventana), como al instalar un nodo.
    """
    if len(series) == 0:
        raise ValueError("La serie del nodo está vacía.")
    inputs = hourly_inputs(series, variety)
    if inputs.timestamps.shape[1] < MIN_HISTORY_H:
        logger.info(
            "Serie de %d horas (< %d): las features de 30 días pueden quedar vacías.",
            inputs.timestamps.shape[1],
            MIN_HISTORY_H,
        )
    arrays = feature_arrays(inputs, irrigation_config)
    names = [*irrigation_config["features"], *irrigation_config["temporal_features"]]
    return {name: float(arrays[name][0, -1]) for name in names}


@dataclass(frozen=True)
class IrrigationModel:
    """Modelo exportado por `train.py`: el estimador y su `metadata.json`."""

    estimator: ClassifierMixin
    metadata: dict[str, Any]

    @property
    def features(self) -> list[str]:
        """Features en el orden en que se entrenó el modelo."""
        return list(self.metadata["features"])

    @property
    def threshold(self) -> float:
        """Probabilidad desde la que se recomienda regar (elegida en validación cruzada)."""
        return float(self.metadata["threshold"])


@dataclass(frozen=True)
class IrrigationPrediction:
    """Lo que devuelve el modelo para una decisión."""

    model_version: str
    probability: float
    threshold: float
    irrigation_recommended: bool


def load_model(version_dir: Path) -> IrrigationModel:
    """Carga `model.joblib` y `metadata.json` de `ml/models/irrigation/<versión>/`.

    Solo se cargan modelos propios: `joblib` ejecuta código al deserializar.
    """
    metadata = json.loads((version_dir / "metadata.json").read_text(encoding="utf-8"))
    for key in ("model_version", "features", "threshold"):
        if key not in metadata:
            raise ValueError(f"{version_dir / 'metadata.json'} no tiene `{key}`.")
    trained_with = metadata.get("scikit_learn")
    if trained_with and trained_with != sklearn.__version__:
        logger.warning(
            "El modelo %s se entrenó con scikit-learn %s y se carga con %s.",
            metadata["model_version"],
            trained_with,
            sklearn.__version__,
        )
    return IrrigationModel(joblib.load(version_dir / "model.joblib"), metadata)


def predict(model: IrrigationModel, features: dict[str, float]) -> IrrigationPrediction:
    """Probabilidad de que convenga regar y la decisión con el umbral de `metadata.json`.

    Las features deben ser exactamente las de `metadata.features`: una que falte o sobre indica
    que el modelo y el cálculo de features no son de la misma versión.
    """
    expected = model.features
    missing = [name for name in expected if name not in features]
    unexpected = [name for name in features if name not in expected]
    if missing or unexpected:
        raise ValueError(
            f"Las features no coinciden con {model.metadata['model_version']}: "
            f"faltan {missing}, sobran {unexpected}."
        )
    row = pd.DataFrame([[features[name] for name in expected]], columns=expected, dtype=float)
    probability = float(model.estimator.predict_proba(row)[0, 1])
    return IrrigationPrediction(
        model_version=model.metadata["model_version"],
        probability=probability,
        threshold=model.threshold,
        irrigation_recommended=probability >= model.threshold,
    )
