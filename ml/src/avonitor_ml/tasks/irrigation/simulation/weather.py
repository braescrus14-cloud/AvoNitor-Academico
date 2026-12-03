"""Clima real, hora a hora, en cada finca simulada.

Junta lo que pasa en Santander y no cabe en un escenario perfecto: el régimen bimodal de
lluvias, rachas secas y lluviosas (cadena de Markov), años de El Niño y La Niña, veranillos
largos, aguaceros extremos, tormentas de tarde, olas de calor, heladas de noches despejadas en
tierra fría y el microclima más húmedo y templado junto a ríos y quebradas.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.simulation import evapotranspiration as et
from avonitor_ml.tasks.irrigation.simulation.episodes import (
    DAYS_PER_YEAR,
    HOURS_PER_DAY,
    daily_to_hourly,
    episode_mask,
)
from avonitor_ml.tasks.irrigation.simulation.forecast import grid_rain_from_local
from avonitor_ml.tasks.irrigation.simulation.sites import Sites

INITIAL_WET_SHARE = 0.4
WARMEST_HOUR = 14
FROST_COLDEST_HOUR = 5
FROST_HALF_WIDTH_H = 4.0
CLEAR_SKY_RATIO_RANGE = (0.3, 1.0)
ANGSTROM_A = 0.25  # Rs = (a + b·n/N)·Ra, ecuación 35 de FAO-56
ANGSTROM_B = 0.50
CLEAR_SKY_BASE = 0.75  # Rso = (0,75 + 2·10⁻⁵·z)·Ra, ecuación 37 de FAO-56
CLEAR_SKY_ALTITUDE_FACTOR = 2e-5
FROST_ALTITUDE_STEP_M = 500.0


@dataclass(frozen=True)
class Weather:
    """Clima real horario. Todos los arreglos son `(fincas, horas)`.

    Cada finca puede tener su propia ventana de fechas (clima real de años distintos), por eso
    `timestamps` y `enso_phase` también van por finca.
    """

    timestamps: np.ndarray
    enso_phase: np.ndarray
    rain_mm: np.ndarray
    grid_rain_mm: np.ndarray
    air_temperature_c: np.ndarray
    air_humidity_pct: np.ndarray
    shortwave_mj_m2_h: np.ndarray
    et0_mm_h: np.ndarray
    drought: np.ndarray
    heatwave: np.ndarray
    frost: np.ndarray


def _enso_by_day(rng: np.random.Generator, years: np.ndarray, spec: dict[str, Any]) -> np.ndarray:
    """Sortea una fase de ENSO por año calendario, la misma para todas las fincas."""
    names = list(spec)
    shares = np.array([spec[name]["share"] for name in names])
    phase_by_year = {year: rng.choice(names, p=shares / shares.sum()) for year in np.unique(years)}
    return np.array([phase_by_year[year] for year in years])


def phase_value(phase: np.ndarray, spec: dict[str, Any], key: str) -> np.ndarray:
    """Valor `key` de la fase de ENSO de cada día."""
    return np.array([spec[name][key] for name in phase], dtype=float)


def _season_wave(day_of_year: np.ndarray, rain: dict[str, Any]) -> np.ndarray:
    """Onda bimodal: +1 en los dos picos de lluvia, -1 en las dos temporadas secas."""
    return np.cos(4 * np.pi * (day_of_year - rain["peak_doy"]) / DAYS_PER_YEAR)


def _daily_rain(
    rng: np.random.Generator,
    rain_factor: np.ndarray,
    drought: np.ndarray,
    rain: dict[str, Any],
    drought_spec: dict[str, Any],
) -> np.ndarray:
    """Lluvia diaria por finca: ocurrencia de Markov y cantidad gamma con aguaceros extremos."""
    n_sites, n_days = drought.shape
    # El factor se reparte entre la frecuencia y la cantidad de lluvia.
    split_factor = np.sqrt(rain_factor)
    wet = np.zeros((n_sites, n_days), dtype=bool)
    previous = rng.random(n_sites) < INITIAL_WET_SHARE
    for day in range(n_days):
        base = np.where(previous, rain["wet_after_wet"], rain["wet_after_dry"])
        dry_spell = np.where(drought[:, day], drought_spec["wet_factor"], 1.0)
        probability = np.clip(
            base * split_factor[day] * dry_spell, 0.0, rain["max_wet_probability"]
        )
        wet[:, day] = rng.random(n_sites) < probability
        previous = wet[:, day]
    scale = rain["mean_mm"] * split_factor / rain["gamma_shape"]
    amount = rng.gamma(rain["gamma_shape"], np.broadcast_to(scale, wet.shape))
    storm = rng.random(wet.shape) < rain["storm_share"]
    return np.where(wet, amount * np.where(storm, rain["storm_factor"], 1.0), 0.0)


def _hourly_rain(
    rng: np.random.Generator, daily_mm: np.ndarray, rain: dict[str, Any]
) -> np.ndarray:
    """Reparte la lluvia de cada día en unas pocas horas seguidas, sobre todo en la tarde."""
    n_sites, n_days = daily_mm.shape
    hourly = np.zeros((n_sites, n_days, HOURS_PER_DAY))
    for site, day in zip(*np.nonzero(daily_mm), strict=True):
        length = int(rng.integers(1, rain["max_storm_hours"] + 1))
        start = int(round(rng.normal(rain["convective_peak_hour"], rain["convective_sd_h"])))
        hours = (start + np.arange(length)) % HOURS_PER_DAY
        hourly[site, day, hours] = daily_mm[site, day] * rng.dirichlet(np.ones(length))
    return hourly.reshape(n_sites, n_days * HOURS_PER_DAY)


def _daily_anomaly(rng: np.random.Generator, shape: tuple[int, int], spec: dict) -> np.ndarray:
    """Anomalía de temperatura con memoria de un día a otro (proceso AR(1))."""
    persistence = spec["persistence"]
    innovation = rng.normal(0.0, spec["sd_c"] * np.sqrt(1 - persistence**2), shape)
    anomaly = np.zeros(shape)
    anomaly[:, 0] = rng.normal(0.0, spec["sd_c"], shape[0])
    for day in range(1, shape[1]):
        anomaly[:, day] = persistence * anomaly[:, day - 1] + innovation[:, day]
    return anomaly


def frost_nights(
    rng: np.random.Generator,
    sites: Sites,
    wet: np.ndarray,
    cloudiness: np.ndarray,
    frost_factor: np.ndarray,
    spec: dict[str, Any],
) -> np.ndarray:
    """Noches de helada: despejadas, secas y en tierra fría; más probables con El Niño."""
    height = np.clip(sites.altitude_m - spec["min_altitude_m"], 0.0, None)[:, None]
    probability = (
        spec["share_per_500m"] * height / FROST_ALTITUDE_STEP_M * np.atleast_2d(frost_factor)
    )
    eligible = ~wet & (cloudiness < spec["max_cloudiness"])
    return eligible & (rng.random(wet.shape) < probability)


def frost_cooling(frost_drop: np.ndarray) -> np.ndarray:
    """Enfriamiento horario de las noches de helada, máximo antes del alba: `(…, días)` → horas."""
    hours = np.arange(HOURS_PER_DAY)
    shape = np.clip(1 - np.abs(hours - FROST_COLDEST_HOUR) / FROST_HALF_WIDTH_H, 0.0, 1.0)
    return (frost_drop[..., None] * shape).reshape(frost_drop.shape[0], -1)


def hourly_temperature(
    daily_mean: np.ndarray, daily_range: np.ndarray, frost_drop: np.ndarray
) -> np.ndarray:
    """Curva diaria con el máximo a media tarde y el enfriamiento de helada antes del alba."""
    hours = np.arange(HOURS_PER_DAY)
    curve = np.cos(2 * np.pi * (hours - WARMEST_HOUR) / HOURS_PER_DAY)
    hourly = daily_mean[..., None] + daily_range[..., None] / 2 * curve
    return hourly.reshape(daily_mean.shape[0], -1) - frost_cooling(frost_drop)


def near_water_weight(sites: Sites, scale_m: float) -> np.ndarray:
    """Peso de 1 a la orilla del agua que se desvanece con la distancia."""
    return np.exp(-sites.water_distance_m / scale_m)[:, None]


def _daily_temperature(
    rng: np.random.Generator,
    sites: Sites,
    season: np.ndarray,
    enso: np.ndarray,
    wet: np.ndarray,
    cloudiness: np.ndarray,
    heatwave: np.ndarray,
    climate: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray]:
    """Media y amplitud diarias de temperatura de cada finca."""
    shape = wet.shape
    daily_mean = (
        climate["temp_sea_level_c"]
        - climate["lapse_c_per_m"] * sites.altitude_m[:, None]
        - climate["seasonal_temp_amp_c"] * season
        + phase_value(enso, climate["enso"], "temp_c")
        + _daily_anomaly(rng, shape, climate["temp_anomaly"])
        - climate["rain_day_cooling_c"] * wet
        + heatwave * rng.uniform(*climate["heatwave"]["extra_c"], shape)
    )
    near_water = near_water_weight(sites, climate["near_water"]["scale_m"])
    water_damping = 1 - (1 - climate["near_water"]["dtr_factor"]) * near_water
    daily_range = (
        climate["dtr_c"]["clear"] * (1 - cloudiness) + climate["dtr_c"]["cloudy"] * cloudiness
    ) * water_damping
    return daily_mean, daily_range


def simulate_weather(sites: Sites, config: dict[str, Any], rng: np.random.Generator) -> Weather:
    """Simula el clima horario de todas las fincas durante `days` días desde `start_date`."""
    climate = config["climate"]
    days = pd.date_range(config["start_date"], periods=config["days"], freq="D")
    shape = (sites.count, len(days))
    enso = _enso_by_day(rng, days.year.to_numpy(), climate["enso"])
    season = _season_wave(days.dayofyear.to_numpy(), climate["rain"])
    rain_factor = (1 + climate["rain"]["season_amplitude"] * season) * phase_value(
        enso, climate["enso"], "rain_factor"
    )
    drought_weight = phase_value(enso, climate["enso"], "drought_factor")
    drought = episodes_by_day(rng, shape, climate["drought"], drought_weight)
    daily_rain = _daily_rain(rng, rain_factor, drought, climate["rain"], climate["drought"])
    wet = daily_rain > 0
    heatwave = episodes_by_day(rng, shape, climate["heatwave"], drought_weight)
    cloud = climate["cloudiness_beta"]
    cloudiness = np.where(wet, rng.beta(*cloud["wet"], shape), rng.beta(*cloud["dry"], shape))
    frost_factor = phase_value(enso, climate["enso"], "frost_factor")
    frost = frost_nights(rng, sites, wet, cloudiness, frost_factor, climate["frost"])
    daily_mean, daily_range = _daily_temperature(
        rng, sites, season, enso, wet, cloudiness, heatwave, climate
    )
    frost_drop = frost * rng.uniform(*climate["frost"]["drop_c"], shape)
    temperature = hourly_temperature(daily_mean, daily_range, frost_drop)
    humidity, vapor = _humidity(
        rng, sites, daily_mean, daily_range, frost_drop, wet, temperature, climate
    )
    radiation = _radiation(sites, days.dayofyear.to_numpy(), cloudiness, config["latitude_deg"])
    wind = climate["wind_ms"]["median"] * rng.lognormal(0.0, climate["wind_ms"]["sd_log"], shape)
    et0 = et.reference_et_mm_h(
        temperature, vapor, radiation["shortwave"], radiation["clear_sky_ratio"],
        daily_to_hourly(wind), sites.altitude_m[:, None],
    )  # fmt: skip
    rain = _hourly_rain(rng, daily_rain, climate["rain"])
    hours = pd.date_range(config["start_date"], periods=rain.shape[1], freq="h").to_numpy()
    return Weather(
        timestamps=np.broadcast_to(hours, rain.shape),
        enso_phase=np.broadcast_to(daily_to_hourly(enso), rain.shape),
        rain_mm=rain,
        grid_rain_mm=grid_rain_from_local(rain, config, rng),
        air_temperature_c=temperature,
        air_humidity_pct=humidity,
        shortwave_mj_m2_h=radiation["shortwave"],
        et0_mm_h=et0,
        drought=daily_to_hourly(drought),
        heatwave=daily_to_hourly(heatwave),
        frost=daily_to_hourly(frost),
    )


def episodes_by_day(
    rng: np.random.Generator, shape: tuple[int, int], spec: dict[str, Any], weight: np.ndarray
) -> np.ndarray:
    """Episodios de varios días (sequías, olas de calor) con la tasa ajustada por ENSO."""
    low, high = spec["length_days"]
    return episode_mask(
        rng,
        shape[0],
        shape[1],
        spec["rate_per_year"],
        (int(low), int(high)),
        DAYS_PER_YEAR,
        weight,
    )


def _radiation(
    sites: Sites, day_of_year: np.ndarray, cloudiness: np.ndarray, latitude_deg: float
) -> dict[str, np.ndarray]:
    """Radiación de onda corta horaria y la razón Rs/Rso de cada día."""
    extraterrestrial = et.extraterrestrial_radiation_mj_m2_day(day_of_year, latitude_deg)[None, :]
    daily = (ANGSTROM_A + ANGSTROM_B * (1 - cloudiness)) * extraterrestrial
    clear_sky = (
        CLEAR_SKY_BASE + CLEAR_SKY_ALTITUDE_FACTOR * sites.altitude_m[:, None]
    ) * extraterrestrial
    ratio = np.clip(daily / clear_sky, *CLEAR_SKY_RATIO_RANGE)
    hourly = daily[..., None] * et.daylight_profile()
    return {
        "shortwave": hourly.reshape(sites.count, -1),
        "clear_sky_ratio": daily_to_hourly(ratio),
    }


def _humidity(
    rng: np.random.Generator,
    sites: Sites,
    daily_mean: np.ndarray,
    daily_range: np.ndarray,
    frost_drop: np.ndarray,
    wet: np.ndarray,
    temperature: np.ndarray,
    climate: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray]:
    """Humedad relativa horaria a partir del punto de rocío del día; también devuelve ea (kPa)."""
    depression = climate["dewpoint_depression_c"]
    near_water = near_water_weight(sites, climate["near_water"]["scale_m"])
    water_factor = 1 - (1 - climate["near_water"]["dewpoint_depression_factor"]) * near_water
    gap = (
        np.where(
            wet,
            rng.uniform(*depression["wet"], wet.shape),
            rng.uniform(*depression["dry"], wet.shape),
        )
        * water_factor
    )
    dew_point = daily_mean - daily_range / 2 - frost_drop - gap
    vapor = daily_to_hourly(et.saturation_vapor_pressure_kpa(dew_point))
    saturation = et.saturation_vapor_pressure_kpa(temperature)
    humidity = np.clip(100.0 * vapor / saturation, 0.0, 100.0)
    return humidity, np.minimum(vapor, saturation)
