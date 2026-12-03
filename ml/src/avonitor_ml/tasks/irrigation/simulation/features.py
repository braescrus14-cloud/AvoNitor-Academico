"""Features del dataset simulado: la serie que vería el sistema, armada desde la simulación.

El cálculo de las features está en `hourly_features.py`, el mismo que usa la puesta en
producción (`serving.py`). Aquí solo se arma su entrada, `HourlyInputs`, con lo que el sistema
sabría de cada finca simulada: las lecturas que llegaron, la lluvia y la ET0 de la celda de
Open-Meteo (no las de la finca), el pronóstico con su error, las caídas del servicio de clima y
las horas en que se regó.
"""

from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.hourly_features import HourlyInputs, feature_arrays
from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation


def hourly_inputs(simulation: Simulation) -> HourlyInputs:
    """La serie horaria de cada finca tal como la tendría el core (`HourlyInputs`)."""
    observed = simulation.observed
    forecast = simulation.forecast
    return HourlyInputs(
        timestamps=simulation.weather.timestamps,
        soil_moisture_pct=observed["soil_moisture_pct"],
        air_temperature_c=observed["air_temperature_c"],
        air_humidity_pct=observed["air_humidity_pct"],
        light_detected=observed["light_detected"],
        rain_mm=simulation.weather.grid_rain_mm,
        et0_mm=forecast.et0_mm_h,
        forecast_24h_mm=forecast.forecast_24h_mm,
        precipitation_probability_pct=forecast.precipitation_probability_pct,
        weather_missing=forecast.outage,
        irrigated=simulation.irrigation_mm > 0,
        variety=list(simulation.sites.variety),
    )


def decision_features(
    simulation: Simulation,
    site_index: np.ndarray,
    hour_index: np.ndarray,
    irrigation_config: dict[str, Any],
) -> pd.DataFrame:
    """Features de cada decisión, con las columnas en el orden de `feature_arrays`."""
    arrays = feature_arrays(hourly_inputs(simulation), irrigation_config)
    return pd.DataFrame({name: values[site_index, hour_index] for name, values in arrays.items()})


def check_feature_lists(frame: pd.DataFrame, irrigation_config: dict[str, Any]) -> None:
    """Verifica que `features` y `temporal_features` de `irrigation.yaml` existan en `frame`."""
    expected = [*irrigation_config["features"], *irrigation_config["temporal_features"]]
    missing = [name for name in expected if name not in frame.columns]
    if missing:
        raise ValueError(f"irrigation.yaml pide features que el simulador no calcula: {missing}")
