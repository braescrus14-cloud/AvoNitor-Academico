"""Clima de cada finca a partir del clima real de Santander (Open-Meteo/ERA5 y ONI de NOAA).

Cada finca toma su municipio y una ventana de fechas distinta dentro de 2015-2025, así que unas
viven El Niño 2015-16, otras La Niña 2020-23 o El Niño 2023-24. Sobre el dato real:

- la temperatura y el punto de rocío se llevan de la altitud de la celda a la de la finca;
- junto al agua la temperatura oscila menos;
- la lluvia de la finca es la de la celda con un factor propio y ruido diario (tormentas locales),
  y el sistema solo ve la de la celda, como en producción;
- se suman heladas de radiación y veranillos más largos que los registrados, porque el
  reanálisis suaviza los extremos y el modelo tiene que haberlos visto.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation import climate_sources
from avonitor_ml.tasks.irrigation.simulation import evapotranspiration as et
from avonitor_ml.tasks.irrigation.simulation.episodes import HOURS_PER_DAY, daily_to_hourly
from avonitor_ml.tasks.irrigation.simulation.sites import Sites
from avonitor_ml.tasks.irrigation.simulation.weather import (
    CLEAR_SKY_ALTITUDE_FACTOR,
    CLEAR_SKY_BASE,
    CLEAR_SKY_RATIO_RANGE,
    Weather,
    episodes_by_day,
    frost_cooling,
    frost_nights,
    near_water_weight,
    phase_value,
)

W_M2_TO_MJ_M2_H = 3600 / 1e6
WIND_10M_TO_2M = 4.87 / np.log(67.8 * 10 - 5.42)  # ecuación 47 de FAO-56
PERCENT = 100.0
FROST_FLAG_C = 2.0
COLUMNS = (
    "temperature_2m",
    "dew_point_2m",
    "precipitation",
    "shortwave_radiation",
    "wind_speed_10m",
    "cloud_cover",
)
MONTHS = 12


@dataclass(frozen=True)
class ClimateRecords:
    """Clima real descargado: horario por municipio, lluvia mensual de referencia y ONI."""

    hourly: dict[str, pd.DataFrame]
    rain_reference: dict[str, pd.DataFrame]
    oni: pd.DataFrame


def _require(path: Path) -> Path:
    """Devuelve `path` o explica cómo descargarlo si no existe."""
    if not path.exists():
        raise FileNotFoundError(
            f"Falta {path}. Descárguelo con `uv run --package avonitor-ml python -m "
            "avonitor_ml.tasks.irrigation.climate_sources`"
        )
    return path


def load_climate_records(
    config: dict[str, Any], directory: Path = climate_sources.CLIMATE_DIR
) -> ClimateRecords:
    """Lee el clima descargado de cada municipio, su lluvia de referencia y el ONI."""
    names = [location["name"] for location in config["real_climate"]["locations"]]
    hourly = {
        name: pd.read_csv(
            _require(climate_sources.location_path(name, directory)),
            parse_dates=["time"],
            usecols=["time", *COLUMNS, "grid_elevation_m"],
        )
        for name in names
    }
    reference = {
        name: pd.read_csv(_require(climate_sources.power_path(name, directory))) for name in names
    }
    oni = pd.read_csv(_require(climate_sources.oni_path(directory)))
    return ClimateRecords(hourly=hourly, rain_reference=reference, oni=oni)


def rain_bias_factors(records: ClimateRecords, spec: dict[str, Any]) -> dict[str, np.ndarray]:
    """Factor mensual por municipio: lluvia de NASA POWER / lluvia de ERA5 en los mismos años.

    Escalamiento lineal (Teutschbein y Seibert, 2012): conserva cuándo llueve en ERA5 y lleva
    el total de cada mes del año al de la referencia. Se limita a `max_bias_factor`.
    """
    first, last = spec["power_years"]
    factors = {}
    for name, hourly in records.hourly.items():
        monthly = hourly.set_index("time")["precipitation"].resample("MS").sum()
        monthly = monthly[(monthly.index.year >= first) & (monthly.index.year <= last)]
        era5 = monthly.groupby(monthly.index.month).mean()
        reference = records.rain_reference[name]
        reference = reference[reference["year"].between(first, last)]
        power = reference.groupby("month")["rain_mm"].mean()
        ratio = (power / era5).reindex(range(1, MONTHS + 1)).fillna(1.0)
        factors[name] = np.clip(ratio.to_numpy(), 0.0, spec["max_bias_factor"])
    return factors


def enso_phase(times: np.ndarray, oni: pd.DataFrame, threshold_c: float) -> np.ndarray:
    """Fase de ENSO de cada instante según el ONI del mes (`neutral` si no hay dato)."""
    index = pd.DatetimeIndex(times.ravel())
    lookup = oni.set_index(["year", "month"])["oni"]
    keys = pd.MultiIndex.from_arrays([index.year, index.month])
    anomaly = lookup.reindex(keys).to_numpy()
    phase = np.where(
        anomaly >= threshold_c, "nino", np.where(anomaly <= -threshold_c, "nina", "neutral")
    )
    return phase.reshape(times.shape)


def _site_windows(
    sites: Sites, records: dict[str, pd.DataFrame], days: int, rng: np.random.Generator
) -> dict[str, np.ndarray]:
    """Extrae una ventana de `days` días por finca y apila cada variable en `(fincas, horas)`."""
    hours = days * HOURS_PER_DAY
    stacked = {name: np.empty((sites.count, hours)) for name in COLUMNS}
    stacked["time"] = np.empty((sites.count, hours), dtype="datetime64[ns]")
    stacked["grid_elevation_m"] = np.empty(sites.count)
    for site, location in enumerate(sites.location):
        record = records[location]
        total_days = len(record) // HOURS_PER_DAY
        if total_days < days:
            raise ValueError(f"{location} tiene {total_days} días y se piden {days}")
        start = int(rng.integers(0, total_days - days + 1)) * HOURS_PER_DAY
        window = record.iloc[start : start + hours]
        for name in COLUMNS:
            stacked[name][site] = window[name].to_numpy(dtype=float)
        stacked["time"][site] = window["time"].to_numpy()
        stacked["grid_elevation_m"][site] = window["grid_elevation_m"].iloc[0]
    return stacked


def _daily(values: np.ndarray, how: str) -> np.ndarray:
    """Agrega `(fincas, horas)` a `(fincas, días)` con `mean` o `sum`."""
    reshaped = values.reshape(values.shape[0], -1, HOURS_PER_DAY)
    return np.nanmean(reshaped, axis=2) if how == "mean" else np.nansum(reshaped, axis=2)


def _location_thresholds(
    records: dict[str, pd.DataFrame], spec: dict[str, Any]
) -> dict[str, tuple[float, float]]:
    """Por municipio: lluvia de 30 días del percentil de sequía y media diaria de ola de calor."""
    thresholds = {}
    for name, record in records.items():
        daily = (
            record.set_index("time")
            .resample("D")
            .agg({"precipitation": "sum", "temperature_2m": "mean"})
        )
        rain_window = daily["precipitation"].rolling(spec["drought_window_days"]).sum().dropna()
        thresholds[name] = (
            float(np.percentile(rain_window, spec["drought_percentile"])),
            float(np.percentile(daily["temperature_2m"], spec["heatwave_percentile"])),
        )
    return thresholds


def _scenario_flags(
    sites: Sites,
    grid_rain_mm: np.ndarray,
    grid_temperature_c: np.ndarray,
    thresholds: dict[str, tuple[float, float]],
    spec: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray]:
    """Marca las horas de sequía (lluvia de 30 días baja) y de ola de calor (día muy caliente)."""
    window_h = spec["drought_window_days"] * HOURS_PER_DAY
    rain_30d = pd.DataFrame(grid_rain_mm.T).rolling(window_h, min_periods=1).sum().to_numpy().T
    drought_limit = np.array([thresholds[name][0] for name in sites.location])[:, None]
    heat_limit = np.array([thresholds[name][1] for name in sites.location])[:, None]
    hot_day = daily_to_hourly(_daily(grid_temperature_c, "mean") > heat_limit)
    return rain_30d < drought_limit, hot_day


def _downscaled_temperature(
    sites: Sites, data: dict[str, np.ndarray], climate: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    """Temperatura y punto de rocío llevados de la altitud de la celda a la de la finca."""
    shift = -climate["lapse_c_per_m"] * (sites.altitude_m - data["grid_elevation_m"])[:, None]
    temperature = data["temperature_2m"] + shift
    daily_mean = daily_to_hourly(_daily(temperature, "mean"))
    damping = 1 - (1 - climate["near_water"]["dtr_factor"]) * near_water_weight(
        sites, climate["near_water"]["scale_m"]
    )
    return daily_mean + (temperature - daily_mean) * damping, data["dew_point_2m"] + shift


def _rain(
    sites: Sites,
    data: dict[str, np.ndarray],
    daily_phase: np.ndarray,
    bias: dict[str, np.ndarray],
    config: dict[str, Any],
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Lluvia que reporta Open-Meteo y lluvia real de la finca, con veranillos sumados."""
    climate, spec = config["climate"], config["real_climate"]
    grid_rain = np.nan_to_num(data["precipitation"])
    days_shape = daily_phase.shape
    augmented = np.zeros(days_shape, dtype=bool)
    if spec["augment_drought"]:
        weight = phase_value(daily_phase.ravel(), climate["enso"], "drought_factor")
        augmented = episodes_by_day(rng, days_shape, climate["drought"], weight.reshape(days_shape))
        grid_rain = grid_rain * np.where(
            daily_to_hourly(augmented), climate["drought"]["wet_factor"], 1
        )
    month = pd.DatetimeIndex(data["time"].ravel()).month.to_numpy().reshape(grid_rain.shape)
    monthly_factor = np.stack([bias[name] for name in sites.location])
    correction = np.take_along_axis(monthly_factor, month - 1, axis=1)
    local = spec["local_rain"]
    site_factor = rng.lognormal(0.0, local["site_factor_sd_log"], (days_shape[0], 1))
    daily_noise = daily_to_hourly(rng.lognormal(0.0, local["daily_sd_log"], days_shape))
    return {
        "grid": grid_rain,
        "local": grid_rain * correction * site_factor * daily_noise,
        "augmented_drought": augmented,
    }


def _augmented_frost(
    sites: Sites,
    local_rain: np.ndarray,
    cloud_cover_pct: np.ndarray,
    daily_phase: np.ndarray,
    config: dict[str, Any],
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Noches de helada de radiación sumadas y su enfriamiento horario."""
    climate = config["climate"]
    days_shape = daily_phase.shape
    if not config["real_climate"]["augment_frost"]:
        return np.zeros(days_shape, dtype=bool), np.zeros(local_rain.shape)
    factor = phase_value(daily_phase.ravel(), climate["enso"], "frost_factor").reshape(days_shape)
    real_frost = config["real_climate"]["frost"]
    first, last = real_frost["night_hours"]
    night = cloud_cover_pct.reshape(*days_shape, HOURS_PER_DAY)[:, :, first:last]
    # Se escala para que el umbral de nubosidad nocturna sea el `max_cloudiness` del generador.
    cloudiness = (
        night.mean(axis=2)
        / real_frost["night_max_cloud_cover_pct"]
        * climate["frost"]["max_cloudiness"]
    )
    spec = {**climate["frost"], "share_per_500m": real_frost["share_per_500m"]}
    wet = _daily(local_rain, "sum") > 0
    frost = frost_nights(rng, sites, wet, cloudiness, factor, spec)
    drop = frost * rng.uniform(*climate["frost"]["drop_c"], days_shape)
    return frost, frost_cooling(drop)


def real_weather(
    sites: Sites,
    records: ClimateRecords,
    config: dict[str, Any],
    rng: np.random.Generator,
) -> Weather:
    """Clima horario de cada finca durante `days` días de clima real de su municipio."""
    spec = config["real_climate"]
    data = _site_windows(sites, records.hourly, config["days"], rng)
    phase = enso_phase(data["time"], records.oni, spec["enso_threshold_c"])
    daily_phase = phase[:, ::HOURS_PER_DAY]
    temperature, dew_point = _downscaled_temperature(sites, data, config["climate"])
    rain = _rain(sites, data, daily_phase, rain_bias_factors(records, spec), config, rng)
    frost, cooling = _augmented_frost(
        sites, rain["local"], data["cloud_cover"], daily_phase, config, rng
    )
    temperature = temperature - cooling
    dew_point = np.minimum(dew_point - cooling, temperature)
    vapor = et.saturation_vapor_pressure_kpa(dew_point)
    humidity = np.clip(PERCENT * vapor / et.saturation_vapor_pressure_kpa(temperature), 0, PERCENT)
    shortwave = np.nan_to_num(data["shortwave_radiation"]) * W_M2_TO_MJ_M2_H
    et0 = et.reference_et_mm_h(
        temperature, vapor, shortwave,
        _clear_sky_ratio(sites, data["time"], shortwave, config["latitude_deg"]),
        data["wind_speed_10m"] * WIND_10M_TO_2M, sites.altitude_m[:, None],
    )  # fmt: skip
    drought_flag, heat_flag = _scenario_flags(
        sites,
        rain["grid"],
        data["temperature_2m"],
        _location_thresholds(records.hourly, spec),
        spec,
    )
    return Weather(
        timestamps=data["time"],
        enso_phase=phase,
        rain_mm=rain["local"],
        grid_rain_mm=rain["grid"],
        air_temperature_c=temperature,
        air_humidity_pct=humidity,
        shortwave_mj_m2_h=shortwave,
        et0_mm_h=et0,
        drought=drought_flag | daily_to_hourly(rain["augmented_drought"]),
        heatwave=heat_flag,
        frost=daily_to_hourly(frost) | (temperature <= FROST_FLAG_C),
    )


def _clear_sky_ratio(
    sites: Sites, times: np.ndarray, shortwave_mj_m2_h: np.ndarray, latitude_deg: float
) -> np.ndarray:
    """Rs/Rso de cada día (para la radiación de onda larga de la ecuación 53)."""
    day_of_year = pd.DatetimeIndex(times[:, ::HOURS_PER_DAY].ravel()).dayofyear.to_numpy()
    extraterrestrial = et.extraterrestrial_radiation_mj_m2_day(day_of_year, latitude_deg).reshape(
        times.shape[0], -1
    )
    clear_sky = (CLEAR_SKY_BASE + CLEAR_SKY_ALTITUDE_FACTOR * sites.altitude_m[:, None]) * (
        extraterrestrial
    )
    ratio = np.clip(_daily(shortwave_mj_m2_h, "sum") / clear_sky, *CLEAR_SKY_RATIO_RANGE)
    return daily_to_hourly(ratio)
