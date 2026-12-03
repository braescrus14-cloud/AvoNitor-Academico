"""Serie horaria de un nodo y features de su última hora: **espejo** de `serving.py` de `ml/`.

Copia fiel de `hourly_inputs`, `_local_hours` y `latest_features` de
`ml/src/avonitor_ml/tasks/irrigation/serving.py`: rellena las horas que falten con `NaN` (sin
clima ni riego), pasa el índice de UTC a la hora local de Colombia y calcula las features con
`irrigation_features.feature_arrays`. La prueba de paridad de `ml/`
(`tests/tasks/irrigation/test_inference_parity.py`) lo vigila; un cambio allá se copia aquí.
"""

import logging
from typing import Any

import numpy as np
import pandas as pd

from avonitor_inference.irrigation_features import MIN_HISTORY_H, HourlyInputs, feature_arrays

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
