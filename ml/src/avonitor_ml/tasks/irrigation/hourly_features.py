"""Features del modelo de riego a partir de la serie horaria de cada nodo.

Es la única definición de las 38 features (`features` y `temporal_features` de
`irrigation.yaml`): la usan el dataset simulado (`simulation/features.py`) y la puesta en
producción (`serving.py`). Recibe `HourlyInputs`, que no depende de la simulación, para que el
core pueda armar la misma entrada desde `telemetry_readings`, `weather_records` e
`irrigation_commands` (`docs/ml/modelos.md`, sección 7).

- Las seis del FDC, con el valor de la hora.
- Variables de ventana: salen de lo que el sistema ya guarda, sin cambiar `contracts/`
  (`docs/agronomia/umbrales.md`, «Variables derivadas propuestas»). Con ellas el modelo puede ver
  qué tan rápido se seca el suelo (y así inferir su textura, el freático o el calor), si la sonda
  está congelada o suelta y cuánto hace que se regó.

Un dato que no llegó queda `NaN`, como en producción: el modelo debe saber decidir sin él.

`services/inference` tiene una copia de este cálculo (no puede importar `avonitor_ml`), que lee
`feature_config` de `metadata.json`. `tests/tasks/irrigation/test_inference_parity.py` exige que
las dos den exactamente las mismas features: un cambio aquí se copia allá en el mismo PR.
"""

import copy
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.simulation.evapotranspiration import vapor_pressure_deficit_kpa
from avonitor_ml.tasks.irrigation.simulation.forecast import window_sum
from avonitor_ml.tasks.irrigation.varieties import variety_traits

HOURS_PER_DAY = 24
SHORT_WINDOW_H = 6
WEEK_H = 7 * HOURS_PER_DAY
CALIBRATION_WINDOW_H = 30 * HOURS_PER_DAY
MAX_HOURS_SINCE_IRRIGATION = 168  # una semana: más allá da igual para el riego
MAX_HOURS_SINCE_RAIN = CALIBRATION_WINDOW_H
# Historia que necesita la hora de decisión para que ninguna feature dependa de lo que pasó
# antes: la ventana de calibración de 30 días más la hora anterior a ella, que decide si en su
# primera hora hubo un mojado. Solo `soil_saturation_hours` puede mirar más atrás (cuenta horas
# seguidas de saturación sin tope).
MIN_HISTORY_H = CALIBRATION_WINDOW_H + 1
RAIN_EVENT_MM = 1.0  # lluvia de la celda que cuenta como «llovió»
# Un aumento de la lectura de al menos 3 puntos en una hora es un mojado (lluvia o riego):
# desde ahí se acumula la ET0, que es lo que el suelo ha perdido (FAO-56, balance de agua).
WETTING_RISE_PCT = 3.0
# Autocalibración: con 30 días de historia, el percentil alto de la lectura se acerca a la
# capacidad de campo de esa sonda en ese suelo (el suelo drena hasta ahí después de llover o
# regar) y el bajo, a lo más seco que llegó. Así se normaliza una sonda sin calibrar.
HIGH_QUANTILE = 0.95
LOW_QUANTILE = 0.05
MIN_CALIBRATION_RANGE_PCT = 5.0
DAYS_PER_YEAR = 365.25
SATURATION_PCT = 90.0  # misma saturación de la regla R1 (umbrales.md 2.1)
MIN_SHARE_OF_WINDOW = 0.5  # una estadística de ventana pide la mitad de las lecturas
# Claves de `irrigation.yaml` que lee `feature_arrays`: los nombres de las features y el catálogo
# de variedades. Además, `labeling.cold_block_temp_c` (umbral de frío propio de cada variedad).
FEATURE_CONFIG_KEYS = (
    "features",
    "temporal_features",
    "varieties",
    "unknown_variety",
    "race_cold_block_temp_c",
)


@dataclass(frozen=True)
class HourlyInputs:
    """Serie horaria de uno o varios nodos: arreglos `(sitios, horas)` y una variedad por sitio.

    Cada columna `h` es una hora en punto. Lo que el core debe poner en cada campo (detalle en
    `docs/ml/modelos.md`, sección 7.1):

    - `timestamps`: la hora en punto, **hora local de Colombia** (`America/Bogota`, UTC-5, sin
      horario de verano) y sin zona (`datetime64`). Define `hour_*` y `season_*`. Las horas
      deben ser consecutivas: una hora sin datos va como fila con `NaN`, no se omite.
    - `soil_moisture_pct`, `air_temperature_c`, `air_humidity_pct`, `light_detected`: lo que el
      nodo reportó para la hora `h`; en la simulación es el estado del aire y del suelo al
      empezar la hora, antes de la lluvia y el riego de esa hora. `NaN` si no llegó nada
      (nodo sin conexión, DHT que no respondió). `light_detected` es 0 o 1.
    - `rain_mm`: lluvia de la celda de Open-Meteo de la fila con marca `h` (la que cayó en la
      hora que termina en `h`), no la de un pluviómetro de la finca. Las features solo usan las
      filas anteriores a `h`. `NaN` cuenta como 0.
    - `et0_mm`: ET0 FAO-56 de la celda (`et0_fao_evapotranspiration` de Open-Meteo) de la misma
      fila. `NaN` cuenta como 0.
    - `forecast_24h_mm`: lluvia pronosticada para las 24 filas con marca `h` a `h + 23`,
      según el pronóstico vigente en `h`.
    - `precipitation_probability_pct`: probabilidad de lluvia en esas mismas 24 h (0-100).
    - `weather_missing`: `True` si en `h` no había un clima válido (la consulta falló o el dato
      está vencido). Vuelve `NaN` las features de clima de esa hora; la lluvia y la ET0 de las
      horas anteriores se siguen usando, así que hay que rellenarlas con `past_days`.
    - `irrigated`: `True` si hubo riego en algún momento de la hora `h`. Las features solo usan
      las horas anteriores.
    - `variety`: `crops.variety` de cada sitio; se convierte en rasgos con el catálogo
      `varieties` de `irrigation.yaml`.
    """

    timestamps: np.ndarray
    soil_moisture_pct: np.ndarray
    air_temperature_c: np.ndarray
    air_humidity_pct: np.ndarray
    light_detected: np.ndarray
    rain_mm: np.ndarray
    et0_mm: np.ndarray
    forecast_24h_mm: np.ndarray
    precipitation_probability_pct: np.ndarray
    weather_missing: np.ndarray
    irrigated: np.ndarray
    variety: Sequence[str]


def feature_config(irrigation_config: dict[str, Any]) -> dict[str, Any]:
    """La parte de `irrigation.yaml` que necesita `feature_arrays`, con su misma forma.

    `train.export_model` la guarda en `metadata.json` como `feature_config`, para que quien sirva
    el modelo calcule las features con el catálogo de variedades con que se entrenó, sin leer
    `ml/configs`. Sirve como `irrigation_config` de `feature_arrays` y de `serving`.
    """
    block = {key: copy.deepcopy(irrigation_config[key]) for key in FEATURE_CONFIG_KEYS}
    # `varieties.cold_block_c` prefiere el umbral propio de la variedad al de sus razas.
    block["labeling"] = {
        "cold_block_temp_c": dict(irrigation_config["labeling"]["cold_block_temp_c"])
    }
    return block


def _rolling(values: np.ndarray, hours: int, how: str) -> np.ndarray:
    """Estadística móvil por finca de las últimas `hours` horas (incluida la actual)."""
    frame = pd.DataFrame(values.T)
    window = frame.rolling(hours, min_periods=max(1, int(hours * MIN_SHARE_OF_WINDOW)))
    return getattr(window, how)().to_numpy().T


def _rolling_quantile(values: np.ndarray, hours: int, quantile: float) -> np.ndarray:
    """Cuantil móvil por finca de las últimas `hours` horas (incluida la actual)."""
    frame = pd.DataFrame(values.T)
    window = frame.rolling(hours, min_periods=max(1, int(hours * MIN_SHARE_OF_WINDOW)))
    return window.quantile(quantile).to_numpy().T


def _calibration(soil: np.ndarray) -> dict[str, np.ndarray]:
    """Rango típico de la sonda en 30 días y la posición de la lectura actual dentro de él."""
    high = _rolling_quantile(soil, CALIBRATION_WINDOW_H, HIGH_QUANTILE)
    low = _rolling_quantile(soil, CALIBRATION_WINDOW_H, LOW_QUANTILE)
    span = np.maximum(high - low, MIN_CALIBRATION_RANGE_PCT)
    return {
        "soil_moisture_p95_30d_pct": high,
        "soil_moisture_p05_30d_pct": low,
        "soil_moisture_relative_30d": (soil - low) / span,
        "soil_moisture_drop_from_max_7d_pct": _rolling(soil, WEEK_H, "max") - soil,
    }


def _previous_hours(values: np.ndarray, hours: int) -> np.ndarray:
    """Suma de las `hours` horas anteriores a la actual (lo ya ocurrido al decidir)."""
    past = window_sum(values, hours, future=False)
    return np.concatenate([np.zeros((values.shape[0], 1)), past[:, :-1]], axis=1)


def _change(values: np.ndarray, hours: int) -> np.ndarray:
    """Diferencia con la lectura de hace `hours` horas (`NaN` si falta alguna)."""
    shifted = np.full_like(values, np.nan)
    shifted[:, hours:] = values[:, :-hours]
    return values - shifted


def _hours_since(event: np.ndarray, cap: int) -> np.ndarray:
    """Horas desde el último evento **anterior** a la hora actual, con un tope."""
    hours = np.arange(event.shape[1])[None, :]
    last = np.where(event, hours, -cap - 1)
    last_before = np.concatenate(
        [np.full((event.shape[0], 1), -cap - 1), np.maximum.accumulate(last, axis=1)[:, :-1]],
        axis=1,
    )
    return np.minimum(hours - last_before, cap).astype(float)


def _consecutive(condition: np.ndarray) -> np.ndarray:
    """Horas seguidas en que se cumple `condition`, hasta la actual."""
    run = np.zeros(condition.shape)
    for hour in range(condition.shape[1]):
        previous = run[:, hour - 1] if hour else 0.0
        run[:, hour] = np.where(condition[:, hour], previous + 1, 0.0)
    return run


def _sum_since(values: np.ndarray, hours_since: np.ndarray) -> np.ndarray:
    """Suma de `values` en las `hours_since` horas anteriores a cada hora."""
    clean = np.nan_to_num(values, nan=0.0)
    cumulative = np.concatenate([np.zeros((clean.shape[0], 1)), np.cumsum(clean, axis=1)], axis=1)
    hours = np.arange(clean.shape[1])[None, :]
    start = np.clip(hours - hours_since.astype(int), 0, None)
    return np.take_along_axis(cumulative, hours, axis=1) - np.take_along_axis(
        cumulative, start, axis=1
    )


def _water_balance(
    soil: np.ndarray, rain: np.ndarray, et0: np.ndarray, weather_missing: np.ndarray
) -> dict[str, np.ndarray]:
    """ET0 reciente, balance de lluvia menos ET0 y ET0 acumulada desde el último mojado."""
    rise = np.diff(soil, axis=1, prepend=np.nan) >= WETTING_RISE_PCT
    since_wetting = _hours_since(rise, CALIBRATION_WINDOW_H)
    return {
        "et0_24h_mm": np.where(weather_missing, np.nan, _previous_hours(et0, HOURS_PER_DAY)),
        "climatic_balance_72h_mm": np.where(
            weather_missing,
            np.nan,
            _previous_hours(rain, 3 * HOURS_PER_DAY) - _previous_hours(et0, 3 * HOURS_PER_DAY),
        ),
        "et0_since_wetting_mm": _sum_since(et0, since_wetting),
        "hours_since_wetting": since_wetting,
    }


def feature_arrays(
    inputs: HourlyInputs, irrigation_config: dict[str, Any]
) -> dict[str, np.ndarray]:
    """Todas las features como arreglos `(sitios, horas)`: la de cada hora de cada sitio."""
    soil = inputs.soil_moisture_pct
    temperature = inputs.air_temperature_c
    humidity = inputs.air_humidity_pct
    light = inputs.light_detected
    rain = inputs.rain_mm
    weather_missing = inputs.weather_missing
    times = pd.DatetimeIndex(inputs.timestamps.ravel())
    shape = soil.shape
    hour_angle = 2 * np.pi * times.hour.to_numpy().reshape(shape) / HOURS_PER_DAY
    year_angle = 2 * np.pi * times.dayofyear.to_numpy().reshape(shape) / DAYS_PER_YEAR

    def weather_value(values: np.ndarray) -> np.ndarray:
        return np.where(weather_missing, np.nan, values)

    arrays = {
        "soil_moisture_pct": soil,
        "air_temperature_c": temperature,
        "air_humidity_pct": humidity,
        "light_detected": light,
        "precipitation_mm": weather_value(_previous_hours(rain, HOURS_PER_DAY)),
        "precipitation_probability_pct": weather_value(inputs.precipitation_probability_pct),
        "soil_moisture_change_6h_pct": _change(soil, SHORT_WINDOW_H),
        "soil_moisture_change_24h_pct": _change(soil, HOURS_PER_DAY),
        "soil_moisture_min_24h_pct": _rolling(soil, HOURS_PER_DAY, "min"),
        "soil_moisture_max_24h_pct": _rolling(soil, HOURS_PER_DAY, "max"),
        "soil_moisture_std_6h_pct": _rolling(soil, SHORT_WINDOW_H, "std"),
        **_calibration(soil),
        "soil_saturation_hours": _consecutive(np.nan_to_num(soil) >= SATURATION_PCT),
        "missing_readings_24h": window_sum(np.isnan(soil).astype(float), HOURS_PER_DAY, False),
        "air_temperature_max_24h_c": _rolling(temperature, HOURS_PER_DAY, "max"),
        "air_temperature_min_24h_c": _rolling(temperature, HOURS_PER_DAY, "min"),
        "vapor_pressure_deficit_24h_kpa": _rolling(
            vapor_pressure_deficit_kpa(temperature, humidity), HOURS_PER_DAY, "mean"
        ),
        "light_hours_24h": _rolling(light, HOURS_PER_DAY, "sum"),
        "precipitation_72h_mm": weather_value(_previous_hours(rain, 3 * HOURS_PER_DAY)),
        "hours_since_rain": _hours_since(rain >= RAIN_EVENT_MM, MAX_HOURS_SINCE_RAIN),
        **_water_balance(soil, rain, inputs.et0_mm, weather_missing),
        "forecast_precipitation_24h_mm": weather_value(inputs.forecast_24h_mm),
        "irrigation_hours_24h": _previous_hours(inputs.irrigated.astype(float), HOURS_PER_DAY),
        "hours_since_irrigation": _hours_since(inputs.irrigated, MAX_HOURS_SINCE_IRRIGATION),
        "hour_sin": np.sin(hour_angle),
        "hour_cos": np.cos(hour_angle),
        "season_sin": np.sin(year_angle),
        "season_cos": np.cos(year_angle),
    }
    traits = variety_traits(list(inputs.variety), irrigation_config)
    for column in traits.columns:
        arrays[column] = np.broadcast_to(traits[column].to_numpy()[:, None], shape)
    return arrays
