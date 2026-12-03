"""Corre la simulación completa: fincas, clima, nivel freático, sensores, riego y suelo.

El bucle avanza hora a hora porque el riego depende de lo que lee el nodo, y lo que lee el nodo
depende del agua que dejó el riego anterior.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.simulation.episodes import DAYS_PER_YEAR, HOURS_PER_DAY
from avonitor_ml.tasks.irrigation.simulation.forecast import (
    Forecast,
    simulate_forecast,
    window_sum,
)
from avonitor_ml.tasks.irrigation.simulation.management import IrrigationController
from avonitor_ml.tasks.irrigation.simulation.real_weather import (
    load_climate_records,
    real_weather,
)
from avonitor_ml.tasks.irrigation.simulation.sensors import (
    SensorFaults,
    SensorProfiles,
    SoilProbe,
    observe_air,
    sample_faults,
    sample_sensor_profiles,
)
from avonitor_ml.tasks.irrigation.simulation.sites import Sites, sample_sites
from avonitor_ml.tasks.irrigation.simulation.soil import SoilParams, soil_params, step
from avonitor_ml.tasks.irrigation.simulation.weather import Weather, simulate_weather

WEEK_H = 7 * HOURS_PER_DAY
INITIAL_AVAILABLE_WATER_SHARE = (0.5, 1.0)


@dataclass(frozen=True)
class Simulation:
    """Todo lo simulado. Los arreglos de dos ejes son `(fincas, horas)`.

    `theta_start` es el contenido de agua real **al empezar** cada hora: es el estado que ve el
    nodo cuando lee y desde donde se calcula la etiqueta de esa hora.
    """

    sites: Sites
    soil: SoilParams
    profiles: SensorProfiles
    faults: SensorFaults
    weather: Weather
    forecast: Forecast
    water_table_m: np.ndarray
    theta_start: np.ndarray
    irrigation_mm: np.ndarray
    pump_failure: np.ndarray
    soil_local_pct: np.ndarray
    observed: dict[str, np.ndarray]


def water_table_depth(sites: Sites, rain_mm: np.ndarray, config: dict[str, Any]) -> np.ndarray:
    """Profundidad del freático por hora: sube con la lluvia de la semana cerca del agua."""
    spec = config["sites_profile"]["water_table"]
    rain_week = window_sum(rain_mm, WEEK_H, future=False)
    proximity = np.exp(-sites.water_distance_m / spec["rise_scale_m"])[:, None]
    rise = spec["rise_max_m"] * np.clip(rain_week / spec["rise_ref_mm"], 0.0, 1.0) * proximity
    beds = np.where(sites.raised_beds, spec["raised_bed_extra_m"], 0.0)[:, None]
    return np.clip(sites.water_table_base_m[:, None] + beds - rise, spec["floor_m"], None)


def _initial_theta(params: SoilParams, rng: np.random.Generator) -> np.ndarray:
    """Arranca cada finca entre la mitad del agua aprovechable y capacidad de campo."""
    share = rng.uniform(*INITIAL_AVAILABLE_WATER_SHARE, params.theta_fc.size)
    return params.theta_wp + share * (params.theta_fc - params.theta_wp)


def _run_hours(
    weather: Weather,
    water_table: np.ndarray,
    params: SoilParams,
    probe: SoilProbe,
    controller: IrrigationController,
    theta: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Bucle horario: el nodo lee, el manejo decide el riego y el suelo avanza una hora."""
    shape = weather.rain_mm.shape
    theta_start, irrigation, soil_local = np.empty(shape), np.empty(shape), np.empty(shape)
    for hour in range(shape[1]):
        theta_start[:, hour] = theta
        soil_local[:, hour] = probe.read(theta, hour)
        irrigation[:, hour] = controller.decide(hour, soil_local[:, hour])
        theta = step(
            theta, weather.rain_mm[:, hour], irrigation[:, hour], weather.et0_mm_h[:, hour],
            water_table[:, hour], params,
        ).theta  # fmt: skip
    return theta_start, irrigation, soil_local


def run_simulation(config: dict[str, Any], seed: int, sites_count: int | None = None) -> Simulation:
    """Simula todas las fincas con la configuración `irrigation_simulation.yaml`."""
    rng = np.random.default_rng(seed)
    sites = sample_sites(sites_count or config["sites"], config, rng)
    if config["climate_source"] == "open_meteo":
        weather = real_weather(sites, load_climate_records(config), config, rng)
    else:
        weather = simulate_weather(sites, config, rng)
    n_hours = weather.rain_mm.shape[1]
    forecast = simulate_forecast(
        weather.grid_rain_mm,
        weather.et0_mm_h,
        config,
        rng,
        config["label"]["horizon_h"],
    )
    params = soil_params(sites, config)
    profiles = sample_sensor_profiles(sites, config, rng)
    faults = sample_faults(sites.count, n_hours, config, rng)
    water_table = water_table_depth(sites, weather.rain_mm, config)
    controller = IrrigationController(sites, config, rng, n_hours)
    probe = SoilProbe(sites, profiles, faults)

    theta_start, irrigation, soil_local = _run_hours(
        weather, water_table, params, probe, controller, _initial_theta(params, rng)
    )

    observed = observe_air(weather, profiles, faults, config, rng)
    observed["soil_moisture_pct"] = np.where(faults.node_offline, np.nan, soil_local)
    return Simulation(
        sites=sites,
        soil=params,
        profiles=profiles,
        faults=faults,
        weather=weather,
        forecast=forecast,
        water_table_m=water_table,
        theta_start=theta_start,
        irrigation_mm=irrigation,
        pump_failure=controller.pump_failure,
        soil_local_pct=soil_local,
        observed=observed,
    )


def site_summary(simulation: Simulation) -> pd.DataFrame:
    """Una fila por finca con sus rasgos y lo que pasó en la simulación, para revisar."""
    frame = simulation.sites.to_frame()
    years = simulation.weather.rain_mm.shape[1] / (HOURS_PER_DAY * DAYS_PER_YEAR)
    frame["dht_type"] = simulation.profiles.dht_type
    frame["rain_mm_per_year"] = simulation.weather.rain_mm.sum(axis=1) / years
    frame["et0_mm_per_day"] = simulation.weather.et0_mm_h.sum(axis=1) / (years * DAYS_PER_YEAR)
    frame["irrigation_mm_per_year"] = simulation.irrigation_mm.sum(axis=1) / years
    frame["start"] = simulation.weather.timestamps[:, 0]
    return frame
