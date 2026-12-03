"""Lo que el sistema sabe del clima: Open-Meteo, con sus errores, y no la lluvia de la finca.

- `grid_rain_mm`: la lluvia de la celda del modelo (~9-11 km). Con ella se calcula la lluvia de
  las últimas horas que ve el modelo, aunque en la finca haya llovido más o menos.
- Pronóstico de las próximas 24 h, desde la hora actual: la lluvia futura de la celda con el error
  medido del pronóstico a un día de Open-Meteo (multiplicativo, que cambia despacio, con sesgo y
  con días de lluvia que el pronóstico no ve). Los «pronósticos históricos» de Open-Meteo no
  sirven para esto: son las primeras horas de cada corrida y coinciden con su reanálisis.
- Probabilidad de lluvia: Open-Meteo no la archiva, así que se modela a partir de la cantidad
  pronosticada, con ruido (la calibración está en `irrigation_simulation.yaml`).
- Caídas del servicio: horas sin dato.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.episodes import (
    HOURS_PER_DAY,
    daily_to_hourly,
    hourly_episode_mask,
)

PERCENT = 100.0


@dataclass(frozen=True)
class Forecast:
    """Pronóstico visto por el sistema en cada hora. Arreglos `(fincas, horas)`."""

    forecast_24h_mm: np.ndarray
    precipitation_probability_pct: np.ndarray
    et0_mm_h: np.ndarray
    outage: np.ndarray


def window_sum(values: np.ndarray, hours: int, future: bool) -> np.ndarray:
    """Suma móvil de `hours` horas por fila, contando la hora actual.

    `future=False` suma la hora actual y las `hours - 1` anteriores; `future=True`, la actual y
    las `hours - 1` siguientes. Los bordes suman lo que hay y los `NaN` cuentan como cero.
    """
    clean = np.nan_to_num(values, nan=0.0)
    padded = np.concatenate([np.zeros((clean.shape[0], 1)), np.cumsum(clean, axis=1)], axis=1)
    index = np.arange(clean.shape[1])
    if future:
        return padded[:, np.minimum(index + hours, clean.shape[1])] - padded[:, index]
    return padded[:, index + 1] - padded[:, np.maximum(index + 1 - hours, 0)]


def grid_rain_from_local(
    local_rain_mm: np.ndarray, config: dict[str, Any], rng: np.random.Generator
) -> np.ndarray:
    """Lluvia que reportaría la celda de Open-Meteo: sesgo fijo por finca y error diario."""
    spec = config["forecast"]
    n_sites, n_hours = local_rain_mm.shape
    site_bias = rng.lognormal(0.0, spec["grid_bias_sd_log"], (n_sites, 1))
    daily_error = daily_to_hourly(
        rng.lognormal(0.0, spec["daily_error_sd_log"], (n_sites, n_hours // HOURS_PER_DAY))
    )
    return local_rain_mm * site_bias * daily_error


def slow_noise(
    rng: np.random.Generator, shape: tuple[int, int], sd: float, persistence: float
) -> np.ndarray:
    """Ruido gaussiano AR(1) por hora: el pronóstico de una hora se parece al de la anterior."""
    innovation = rng.normal(0.0, sd * np.sqrt(1 - persistence**2), shape)
    noise = np.empty(shape)
    noise[:, 0] = rng.normal(0.0, sd, shape[0])
    for hour in range(1, shape[1]):
        noise[:, hour] = persistence * noise[:, hour - 1] + innovation[:, hour]
    return noise


def simulate_forecast(
    grid_rain_mm: np.ndarray,
    et0_mm_h: np.ndarray,
    config: dict[str, Any],
    rng: np.random.Generator,
    horizon_h: int,
) -> Forecast:
    """Arma el pronóstico de `horizon_h` horas, la probabilidad de lluvia y la ET0 de la celda.

    La ET0 (`et0_fao_evapotranspiration` de Open-Meteo) es la de la finca con un error diario:
    la celda no tiene la altitud ni el microclima exactos de la finca.
    """
    spec = config["forecast"]
    shape = grid_rain_mm.shape
    log_error = spec["amount_bias_log"] + slow_noise(
        rng, shape, spec["amount_error_sd_log"], spec["noise_persistence"]
    )
    missed_day = rng.random((shape[0], shape[1] // HOURS_PER_DAY)) < spec["missed_rain_share"]
    missed = np.where(daily_to_hourly(missed_day), spec["missed_rain_factor"], 1.0)
    amount = window_sum(grid_rain_mm, horizon_h, future=True) * np.exp(log_error) * missed
    logit = (
        spec["prob_intercept"]
        + spec["prob_slope"] * np.log1p(amount)
        + slow_noise(rng, shape, spec["prob_noise_sd"], spec["noise_persistence"])
    )
    probability = PERCENT / (1 + np.exp(-logit))
    outage = hourly_episode_mask(rng, shape[0], shape[1], spec["outage"])
    et0_error = daily_to_hourly(
        rng.lognormal(0.0, spec["et0_error_sd_log"], (shape[0], shape[1] // HOURS_PER_DAY))
    )
    return Forecast(
        forecast_24h_mm=amount,
        precipitation_probability_pct=np.round(probability),
        et0_mm_h=et0_mm_h * et0_error,
        outage=outage,
    )
