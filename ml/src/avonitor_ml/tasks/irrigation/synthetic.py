"""Generador de lecturas sintéticas para entrenar el modelo de riego mientras no hay datos reales.

Un solo dataset mezcla Hass, Lorena y Criollo, cada una con el clima de su zona, y se etiqueta
con la guarda de frío más conservadora de las tres (decisión del 2026-11-18). Cada fila es un
instante independiente: primero se sortea el estado real del cultivo, se
etiqueta con la regla R1-R6 sobre ese estado y después se le suma el ruido del sensor a lo
que ve el modelo. Así el modelo aprende a decidir con lecturas imperfectas, como en campo, y
no copia la regla al 100 %. Supuestos y límites en `docs/ml/etiquetado.md`, sección 4.
"""

from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.tasks.irrigation.labeling import (
    RULE_COLUMN,
    TARGET,
    LabelingThresholds,
    label_irrigation,
)

HOURS_PER_DAY = 24
# Hora del día más caliente: la curva diaria de temperatura tiene su pico a media tarde.
WARMEST_HOUR = 15
# Rango que mide el DHT22 (umbrales.md, sección 3): las lecturas se recortan a él.
AIR_HUMIDITY_RANGE_PCT = (0.0, 100.0)
# Humedad relativa base y cuánto baja por cada °C sobre la media de la zona [PROVISIONAL].
BASE_AIR_HUMIDITY_PCT = 75.0
AIR_HUMIDITY_DROP_PCT_PER_C = 2.5
# Cuánto sube la humedad relativa por cada punto de probabilidad de lluvia [PROVISIONAL].
AIR_HUMIDITY_PCT_PER_FORECAST_PCT = 0.15
SOIL_MOISTURE_BASE_RANGE_PCT = (10.0, 100.0)
VARIETY_COLUMN = "variety"


def _air_temperature(
    rng: np.random.Generator, hours: np.ndarray, climate: dict[str, np.ndarray]
) -> np.ndarray:
    """Temperatura con curva diaria y unas pocas noches frías para cubrir la regla R4."""
    phase = 2 * np.pi * (hours - WARMEST_HOUR) / HOURS_PER_DAY
    daily = climate["mean_c"] + climate["amplitude_c"] * np.cos(phase)
    temperature = daily + rng.normal(0.0, climate["sd_c"])
    cold_snap = rng.random(hours.size) < climate["cold_snap_share"]
    cold_temperature = rng.uniform(climate["cold_snap_low_c"], climate["cold_snap_high_c"])
    return np.where(cold_snap, cold_temperature, temperature)


def _climate_by_row(varieties: np.ndarray, climates: dict[str, Any]) -> dict[str, np.ndarray]:
    """Pasa el clima de cada variedad a un arreglo con un valor por fila."""
    names = ("mean_c", "amplitude_c", "sd_c", "cold_snap_share")
    per_row = {name: np.array([climates[variety][name] for variety in varieties]) for name in names}
    per_row["cold_snap_low_c"] = np.array([climates[v]["cold_snap_c"][0] for v in varieties])
    per_row["cold_snap_high_c"] = np.array([climates[v]["cold_snap_c"][1] for v in varieties])
    return per_row


def generate_true_state(
    rows: int, config: dict[str, Any], rng: np.random.Generator
) -> pd.DataFrame:
    """Sortea el estado real (sin ruido de sensor) de `rows` instantes de las tres variedades."""
    synthetic = config["synthetic"]
    weights = synthetic["variety_weights"]
    names = list(weights)
    shares = np.array([weights[name] for name in names], dtype=float)
    varieties = rng.choice(names, size=rows, p=shares / shares.sum())
    climate = _climate_by_row(varieties, synthetic["climate"])
    rainy = rng.random(rows) < synthetic["rainy_season_share"]

    def by_season(values: dict[str, Any]) -> np.ndarray:
        return np.where(rainy, values["rainy"], values["dry"])

    rained = rng.random(rows) < by_season(synthetic["rain_day_share"])
    precipitation_mm = np.where(rained, rng.exponential(by_season(synthetic["rain_mean_mm"])), 0.0)

    forecast_beta = synthetic["forecast_prob_beta"]
    beta_a = np.where(rainy, forecast_beta["rainy"][0], forecast_beta["dry"][0])
    beta_b = np.where(rainy, forecast_beta["rainy"][1], forecast_beta["dry"][1])
    precipitation_probability_pct = 100.0 * rng.beta(beta_a, beta_b)

    low, high = SOIL_MOISTURE_BASE_RANGE_PCT
    soil_base = low + (high - low) * rng.beta(*synthetic["soil_moisture_beta"], rows)
    soil_moisture_pct = np.clip(
        soil_base + synthetic["soil_wetting_pct_per_mm"] * precipitation_mm, 0.0, 100.0
    )

    hours = rng.integers(0, HOURS_PER_DAY, rows)
    air_temperature_c = _air_temperature(rng, hours, climate)
    air_humidity_pct = np.clip(
        BASE_AIR_HUMIDITY_PCT
        - AIR_HUMIDITY_DROP_PCT_PER_C * (air_temperature_c - climate["mean_c"])
        + AIR_HUMIDITY_PCT_PER_FORECAST_PCT * precipitation_probability_pct,
        *AIR_HUMIDITY_RANGE_PCT,
    )
    first_light, last_light = synthetic["light_hours"]
    light_detected = (hours >= first_light) & (hours < last_light)

    return pd.DataFrame(
        {
            "soil_moisture_pct": soil_moisture_pct,
            "air_temperature_c": air_temperature_c,
            "air_humidity_pct": air_humidity_pct,
            "light_detected": light_detected.astype(int),
            "precipitation_mm": precipitation_mm,
            "precipitation_probability_pct": precipitation_probability_pct,
            VARIETY_COLUMN: varieties,
        }
    )


def add_sensor_noise(
    true_state: pd.DataFrame, config: dict[str, Any], rng: np.random.Generator
) -> pd.DataFrame:
    """Suma el error de medición del nodo. La lluvia viene de Open-Meteo y no lleva ruido."""
    observed = true_state.copy()
    for column, sd in config["synthetic"]["noise_sd"].items():
        observed[column] = observed[column] + rng.normal(0.0, sd, len(observed))
    observed["soil_moisture_pct"] = observed["soil_moisture_pct"].clip(0.0, 100.0)
    observed["air_humidity_pct"] = observed["air_humidity_pct"].clip(*AIR_HUMIDITY_RANGE_PCT)
    return observed


def generate_dataset(
    rows: int, temperature_sensor: str, config: dict[str, Any], seed: int
) -> pd.DataFrame:
    """Devuelve las seis features observadas, la etiqueta, la regla que la decidió y la variedad.

    La etiqueta sale del estado real; las features, de lo que mediría el nodo. `label_rule` y
    `variety` sirven para revisar el dataset y no son features del modelo.
    """
    rng = np.random.default_rng(seed)
    thresholds = LabelingThresholds.most_conservative(config, temperature_sensor)
    true_state = generate_true_state(rows, config, rng)
    labels = label_irrigation(true_state, thresholds)[[TARGET, RULE_COLUMN]]
    observed = add_sensor_noise(true_state, config, rng)
    return pd.concat([observed[config["features"]], labels, true_state[VARIETY_COLUMN]], axis=1)
