"""Modelo de riego exportado por `ml/`: carga, validación y predicción de una serie horaria.

El modelo es la carpeta que escribe `train.export_model` (`model.joblib` y `metadata.json`). Las
features se calculan con `irrigation_series`, espejo de `ml/`, usando el `feature_config` de
`metadata.json`, y se predice igual que `serving.predict` de `ml/`: probabilidad de la clase 1
y `probability >= metadata.threshold`.

Si el modelo falta o no sirve, el servicio arranca igual y dice por qué (`ModelStatus.reason`).
"""

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn

from avonitor_inference.irrigation_features import FEATURE_CONFIG_KEYS
from avonitor_inference.irrigation_series import FLAG_COLUMNS, NUMERIC_COLUMNS, latest_features
from avonitor_inference.schemas import (
    IrrigationHour,
    IrrigationPrediction,
    IrrigationPredictRequest,
)

logger = logging.getLogger(__name__)

REQUIRED_METADATA = ("model_version", "features", "threshold", "feature_config")
# La LDR da luz sí o no por lectura; la hora cuenta con luz si la vio al menos la mitad de las
# lecturas (docs/ml/modelos.md, 7.1), como el promedio horario que compara la simulación.
LIGHT_DETECTED_SHARE = 0.5
# Una cadena vacía no está en el catálogo: la variedad se trata como `unknown_variety`.
UNKNOWN_VARIETY = ""


class InvalidModelError(Exception):
    """La carpeta del modelo no tiene un modelo de riego que este servicio pueda servir."""


@dataclass(frozen=True)
class IrrigationModel:
    """El estimador de `model.joblib` y su `metadata.json`."""

    estimator: Any
    metadata: dict[str, Any]

    @property
    def version(self) -> str:
        """`metadata.model_version`, p. ej. `irrigation-0.2.0`."""
        return str(self.metadata["model_version"])

    @property
    def features(self) -> list[str]:
        """Features en el orden en que se entrenó el modelo."""
        return list(self.metadata["features"])

    @property
    def threshold(self) -> float:
        """Probabilidad desde la que se recomienda regar."""
        return float(self.metadata["threshold"])

    @property
    def feature_config(self) -> dict[str, Any]:
        """Nombres de las features y catálogo de variedades con que se entrenó."""
        return self.metadata["feature_config"]


@dataclass(frozen=True)
class ModelStatus:
    """El modelo cargado o, si no hay, el motivo."""

    model: IrrigationModel | None
    reason: str = ""


def _read_metadata(version_dir: Path) -> dict[str, Any]:
    """`metadata.json` con las claves que usa este servicio; `InvalidModelError` si no."""
    path = version_dir / "metadata.json"
    try:
        metadata = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InvalidModelError(f"No se pudo leer {path}: {error}") from error
    if not isinstance(metadata, dict) or not isinstance(metadata.get("feature_config"), dict):
        raise InvalidModelError(f"{path} no tiene un objeto feature_config.")
    missing = [key for key in REQUIRED_METADATA if key not in metadata]
    if missing:
        raise InvalidModelError(f"A {path} le faltan {missing}.")
    config = metadata["feature_config"]
    missing = [key for key in (*FEATURE_CONFIG_KEYS, "labeling") if key not in config]
    if missing:
        raise InvalidModelError(f"Al feature_config de {path} le faltan {missing}.")
    threshold = metadata["threshold"]
    if not isinstance(threshold, int | float) or not 0 < threshold < 1:
        raise InvalidModelError(f"El umbral de {path} no está entre 0 y 1.")
    return metadata


def _check_features(model: IrrigationModel) -> None:
    """Exige que las features calculadas sean exactamente `metadata.features`, en su orden."""
    probe = pd.DataFrame(
        {**dict.fromkeys(NUMERIC_COLUMNS, np.nan), **dict.fromkeys(FLAG_COLUMNS, False)},
        index=pd.DatetimeIndex(["2026-01-01T00:00"], tz="UTC"),
    )
    computed = list(latest_features(probe, UNKNOWN_VARIETY, model.feature_config))
    if set(computed) != set(model.features):
        raise InvalidModelError(
            f"Las features de {model.version} no son las que calcula este servicio: el modelo "
            f"pide {sorted(set(model.features) - set(computed))} y no usa "
            f"{sorted(set(computed) - set(model.features))}."
        )
    if computed != model.features:
        raise InvalidModelError(f"Las features de {model.version} vienen en otro orden.")
    trained_on = getattr(model.estimator, "feature_names_in_", None)
    if trained_on is not None and list(trained_on) != model.features:
        raise InvalidModelError("model.joblib no se entrenó con las features de su metadata.")


def load_model(version_dir: Path) -> IrrigationModel:
    """Carga y valida el modelo de `version_dir`; `InvalidModelError` si no sirve.

    Solo se cargan modelos propios: `joblib` ejecuta código al deserializar.
    """
    metadata = _read_metadata(version_dir)
    trained_with = metadata.get("scikit_learn")
    if trained_with != sklearn.__version__:
        logger.warning(
            "El modelo %s se entrenó con scikit-learn %s y se carga con %s: "
            "las predicciones pueden cambiar.",
            metadata["model_version"],
            trained_with,
            sklearn.__version__,
        )
    model_path = version_dir / "model.joblib"
    try:
        estimator = joblib.load(model_path)
    except Exception as error:  # joblib puede fallar con cualquier error al deserializar
        raise InvalidModelError(f"No se pudo cargar {model_path}: {error}") from error
    if not hasattr(estimator, "predict_proba"):
        raise InvalidModelError("model.joblib no es un clasificador con predict_proba.")
    model = IrrigationModel(estimator, metadata)
    try:
        _check_features(model)
    except (AttributeError, KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        # Un `feature_config` con otra forma rompe el cálculo de las features.
        raise InvalidModelError(
            f"El feature_config de {model.version} no sirve: {error!r}"
        ) from error
    return model


def load_status(version_dir: Path | None) -> ModelStatus:
    """El modelo de `IRRIGATION_MODEL_DIR` o el motivo por el que no hay, sin lanzar errores."""
    if version_dir is None:
        return ModelStatus(None, "IRRIGATION_MODEL_DIR no está configurada.")
    try:
        model = load_model(version_dir)
    except InvalidModelError as error:
        logger.error("Sin modelo de riego: %s", error)
        return ModelStatus(None, str(error))
    logger.info("Modelo de riego %s cargado desde %s", model.version, version_dir)
    return ModelStatus(model)


def series_from_hours(hours: list[IrrigationHour]) -> pd.DataFrame:
    """La serie del nodo como la espera `irrigation_series`: índice UTC y una fila por hora.

    `light_detected` llega como la fracción de lecturas con luz y pasa a 0/1 con
    `LIGHT_DETECTED_SHARE`; `null` queda `NaN`.
    """
    rows = []
    for row in hours:
        values = row.model_dump()
        light = values["light_detected"]
        if light is not None:
            values["light_detected"] = 1.0 if light >= LIGHT_DETECTED_SHARE else 0.0
        rows.append(values)
    frame = pd.DataFrame(rows, columns=["hour", *NUMERIC_COLUMNS, *FLAG_COLUMNS])
    index = pd.DatetimeIndex(frame.pop("hour")).tz_convert("UTC")
    return frame.astype({column: float for column in NUMERIC_COLUMNS}).set_axis(index)


def predict(model: IrrigationModel, request: IrrigationPredictRequest) -> IrrigationPrediction:
    """Features de la última hora de la serie y la recomendación del modelo."""
    series = series_from_hours(request.hours)
    features = latest_features(series, request.variety or UNKNOWN_VARIETY, model.feature_config)
    values = [[features[name] for name in model.features]]
    row = pd.DataFrame(values, columns=model.features, dtype=float)
    probability = float(model.estimator.predict_proba(row)[0, 1])
    return IrrigationPrediction(
        model_version=model.version,
        irrigation_recommended=probability >= model.threshold,
        probability=probability,
        threshold=model.threshold,
        features={
            name: None if math.isnan(features[name]) else features[name] for name in model.features
        },
    )
