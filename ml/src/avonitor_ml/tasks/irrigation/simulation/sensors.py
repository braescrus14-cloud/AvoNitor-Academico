"""Lo que mide el nodo, con los defectos de los sensores baratos del prototipo.

- **YL-100 (suelo):** resistivo, calibrado con dos puntos (seco y en agua), así que el mismo
  porcentaje significa distinta agua disponible en cada suelo. Tiene ganancia, desfase y curva
  propios de cada sonda, se corroe y lee cada vez más seco, la sal de las abonadas sube la
  lectura, se congela, y si se suelta lee 0 % (ADC en 4095), que parece suelo seco.
- **DHT11 o DHT22 (aire):** sesgo de fábrica, ruido, resolución de 1 °C y 1 % en el DHT11, que
  además solo mide humedad entre 20 y 90 %. A veces no responde.
- **LDR digital:** dice luz o no según el umbral que dejó el potenciómetro del módulo.
- **Nodo sin conexión:** el backend no recibe nada, pero el firmware sigue leyendo y regando.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.episodes import (
    DAYS_PER_YEAR,
    HOURS_PER_DAY,
    hourly_episode_mask,
)
from avonitor_ml.tasks.irrigation.simulation.evapotranspiration import MJ_M2_H_TO_W_M2
from avonitor_ml.tasks.irrigation.simulation.sites import Sites
from avonitor_ml.tasks.irrigation.simulation.weather import Weather

HOURS_PER_YEAR = DAYS_PER_YEAR * HOURS_PER_DAY
PERCENT = 100.0
SOIL_READING_DECIMALS = 1


@dataclass(frozen=True)
class SensorProfiles:
    """Rasgos fijos de los sensores de cada nodo (un valor por finca)."""

    dht_type: np.ndarray
    soil_gain: np.ndarray
    soil_offset_pct: np.ndarray
    soil_exponent: np.ndarray
    soil_drift_pct_per_h: np.ndarray
    theta_residual: np.ndarray
    temp_bias_c: np.ndarray
    humidity_bias_pct: np.ndarray
    ldr_threshold_w_m2: np.ndarray


@dataclass(frozen=True)
class SensorFaults:
    """Fallas y perturbaciones por hora. Arreglos `(fincas, horas)`."""

    soil_stuck: np.ndarray
    soil_disconnected: np.ndarray
    dht_dropout: np.ndarray
    node_offline: np.ndarray
    salinity_pct: np.ndarray
    soil_noise_pct: np.ndarray


def sample_sensor_profiles(
    sites: Sites, config: dict[str, Any], rng: np.random.Generator
) -> SensorProfiles:
    """Sortea el tipo de DHT y la calibración imperfecta de cada nodo."""
    spec = config["sensors"]
    count = sites.count
    names = list(spec["dht_weights"])
    shares = np.array([spec["dht_weights"][name] for name in names], dtype=float)
    dht_type = rng.choice(names, size=count, p=shares / shares.sum())
    temp_bias = np.array([spec["dht"][name]["temp_bias_c"] for name in dht_type])
    humidity_bias = np.array([spec["dht"][name]["rh_bias_pct"] for name in dht_type])
    soil = spec["soil"]
    return SensorProfiles(
        dht_type=dht_type,
        soil_gain=rng.uniform(*soil["gain"], count),
        soil_offset_pct=rng.normal(0.0, soil["offset_sd_pct"], count),
        soil_exponent=rng.uniform(*soil["curve_exponent"], count),
        soil_drift_pct_per_h=rng.uniform(*soil["drift_pct_per_year"], count) / HOURS_PER_YEAR,
        theta_residual=soil["residual_fraction_of_wp"] * sites.theta_wp,
        temp_bias_c=rng.uniform(-temp_bias, temp_bias),
        humidity_bias_pct=rng.uniform(-humidity_bias, humidity_bias),
        ldr_threshold_w_m2=rng.uniform(*spec["ldr_threshold_w_m2"], count),
    )


def _salinity(rng: np.random.Generator, shape: tuple[int, int], spec: dict) -> np.ndarray:
    """Subida de la lectura tras cada abonada, que se lava en unos días."""
    jumps = (rng.random(shape) < spec["rate_per_year"] / HOURS_PER_YEAR) * rng.uniform(
        *spec["jump_pct"], shape
    )
    decay = np.exp(-1.0 / (spec["decay_days"] * HOURS_PER_DAY))
    salinity = np.zeros(shape)
    for hour in range(1, shape[1]):
        salinity[:, hour] = salinity[:, hour - 1] * decay + jumps[:, hour]
    return salinity


def sample_faults(
    n_sites: int, n_hours: int, config: dict[str, Any], rng: np.random.Generator
) -> SensorFaults:
    """Sortea cuándo falla cada sensor y cuándo el nodo queda sin conexión."""
    spec = config["sensors"]
    faults = spec["faults"]
    shape = (n_sites, n_hours)
    return SensorFaults(
        soil_stuck=hourly_episode_mask(rng, n_sites, n_hours, faults["soil_stuck"]),
        soil_disconnected=hourly_episode_mask(rng, n_sites, n_hours, faults["soil_disconnected"]),
        dht_dropout=hourly_episode_mask(rng, n_sites, n_hours, faults["dht_dropout"]),
        node_offline=hourly_episode_mask(rng, n_sites, n_hours, faults["node_offline"]),
        salinity_pct=_salinity(rng, shape, spec["salinity"]),
        soil_noise_pct=rng.normal(0.0, spec["soil"]["noise_sd_pct"], shape),
    )


class SoilProbe:
    """Lectura local del YL-100 hora a hora; la usa el firmware para decidir el riego."""

    def __init__(self, sites: Sites, profiles: SensorProfiles, faults: SensorFaults) -> None:
        """Guarda los rasgos del sensor de cada finca y sus fallas."""
        self._sites = sites
        self._profiles = profiles
        self._faults = faults
        self._last = np.full(sites.count, np.nan)

    def read(self, theta: np.ndarray, hour: int) -> np.ndarray:
        """Porcentaje que reporta cada sonda con el contenido de agua real `theta`."""
        profiles, faults = self._profiles, self._faults
        span = self._sites.theta_sat - profiles.theta_residual
        wetness = np.clip((theta - profiles.theta_residual) / span, 0.0, 1.0)
        value = (
            PERCENT * profiles.soil_gain * wetness**profiles.soil_exponent
            + profiles.soil_offset_pct
            - profiles.soil_drift_pct_per_h * hour
            + faults.salinity_pct[:, hour]
            + faults.soil_noise_pct[:, hour]
        )
        value = np.round(np.clip(value, 0.0, PERCENT), SOIL_READING_DECIMALS)
        value = np.where(faults.soil_disconnected[:, hour], 0.0, value)
        frozen = faults.soil_stuck[:, hour] & ~np.isnan(self._last)
        value = np.where(frozen, self._last, value)
        self._last = value
        return value


def _quantize(values: np.ndarray, resolution: np.ndarray) -> np.ndarray:
    """Redondea cada valor a la resolución de su sensor."""
    return np.round(values / resolution) * resolution


def observe_air(
    weather: Weather,
    profiles: SensorProfiles,
    faults: SensorFaults,
    config: dict[str, Any],
    rng: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Temperatura, humedad y luz tal como llegan al backend (`NaN` si no llegaron)."""
    spec = config["sensors"]["dht"]

    def per_sensor(key: str) -> np.ndarray:
        return np.array([spec[name][key] for name in profiles.dht_type], dtype=float)[:, None]

    shape = weather.air_temperature_c.shape
    resolution = per_sensor("resolution")
    temperature = _quantize(
        weather.air_temperature_c
        + profiles.temp_bias_c[:, None]
        + rng.normal(0.0, 1.0, shape) * per_sensor("temp_sd_c"),
        resolution,
    )
    temp_ranges = np.array([spec[name]["temp_range"] for name in profiles.dht_type])
    temperature = np.clip(temperature, temp_ranges[:, :1], temp_ranges[:, 1:])
    humidity = _quantize(
        weather.air_humidity_pct
        + profiles.humidity_bias_pct[:, None]
        + rng.normal(0.0, 1.0, shape) * per_sensor("rh_sd_pct"),
        resolution,
    )
    rh_ranges = np.array([spec[name]["rh_range"] for name in profiles.dht_type])
    humidity = np.clip(humidity, rh_ranges[:, :1], rh_ranges[:, 1:])
    light = (
        weather.shortwave_mj_m2_h * MJ_M2_H_TO_W_M2 > profiles.ldr_threshold_w_m2[:, None]
    ).astype(float)
    missing_dht = faults.dht_dropout | faults.node_offline
    return {
        "air_temperature_c": np.where(missing_dht, np.nan, temperature),
        "air_humidity_pct": np.where(missing_dht, np.nan, humidity),
        "light_detected": np.where(faults.node_offline, np.nan, light),
    }
