"""Etiqueta física del riego: ¿la finca entra en estrés hídrico si no se riega?

Para cada decisión (finca, hora) se avanza el balance de agua **sin regar** durante
`horizon_h` horas con el clima que de verdad ocurrió, incluida la lluvia que el pronóstico no
vio. Si el agotamiento pasa el agua fácilmente aprovechable (RAW) en ese lapso, hacía falta
regar (`1`). La salvaguarda de frío se mantiene: con la temperatura real en el umbral de helada
de la variedad no se riega (`0`), como en la regla R4.

La etiqueta sale del estado real, que el modelo nunca ve: el suelo, el freático y la lluvia de la
finca. Por eso aprenderla exige inferir, no copiar un umbral.
"""

from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.labeling import TARGET
from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation
from avonitor_ml.tasks.irrigation.simulation.soil import (
    depletion_mm,
    is_stressed,
    is_waterlogged,
    step,
)
from avonitor_ml.tasks.irrigation.varieties import cold_block_c


def decision_labels(
    simulation: Simulation,
    site_index: np.ndarray,
    hour_index: np.ndarray,
    horizon_h: int,
    cold_block_temp_c: dict[str, float],
) -> pd.DataFrame:
    """Etiqueta y datos de revisión de cada decisión `(site_index[i], hour_index[i])`.

    `hour_index + horizon_h` no puede pasar del final de la simulación.
    """
    weather = simulation.weather
    if np.any(hour_index + horizon_h > weather.rain_mm.shape[1]):
        raise ValueError("Hay decisiones sin horizonte completo al final de la simulación")
    params = simulation.soil.take(site_index)
    theta = simulation.theta_start[site_index, hour_index]
    start_depletion = depletion_mm(theta, params)
    hours_to_stress = np.where(is_stressed(theta, params), 0.0, np.nan)
    for ahead in range(horizon_h):
        hour = hour_index + ahead
        theta = step(
            theta,
            weather.rain_mm[site_index, hour],
            np.zeros(site_index.size),
            weather.et0_mm_h[site_index, hour],
            simulation.water_table_m[site_index, hour],
            params,
        ).theta
        newly = is_stressed(theta, params) & np.isnan(hours_to_stress)
        hours_to_stress[newly] = ahead + 1

    varieties = simulation.sites.variety[site_index]
    cold_limit = np.array([cold_block_temp_c[name] for name in varieties])
    frost_block = weather.air_temperature_c[site_index, hour_index] <= cold_limit
    needs_water = ~np.isnan(hours_to_stress)
    return pd.DataFrame(
        {
            TARGET: (needs_water & ~frost_block).astype(int),
            "hours_to_stress": hours_to_stress,
            "depletion_share": start_depletion / params.total_available_mm,
            "frost_block": frost_block,
            "waterlogged": is_waterlogged(simulation.theta_start[site_index, hour_index], params),
        }
    )


def cold_limits(varieties: np.ndarray, irrigation_config: dict[str, Any]) -> dict[str, float]:
    """Umbral de frío de cada variedad presente (`varieties.cold_block_c`, sin margen).

    La etiqueta usa la temperatura real, así que no suma el error del sensor.
    """
    return {name: cold_block_c(name, irrigation_config) for name in np.unique(varieties)}
