"""Regla de etiquetado del riego (R1-R6) para armar el dataset del modelo.

La regla está explicada, con la fuente de cada umbral, en `docs/ml/etiquetado.md`. Los
valores viven en `ml/configs/irrigation.yaml` (sección `labeling`).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import numpy as np
import pandas as pd

TARGET = "irrigation_recommended"
RULE_COLUMN = "label_rule"

# Columnas que la regla necesita; la humedad del aire y la luz no deciden la etiqueta.
REQUIRED_COLUMNS = (
    "soil_moisture_pct",
    "air_temperature_c",
    "precipitation_mm",
    "precipitation_probability_pct",
)


class LabelRule(StrEnum):
    """Regla que decidió la etiqueta, en el orden en que se evalúan."""

    SOIL_SATURATED = "R1"
    RAIN_LAST_24H = "R2"
    RAIN_FORECAST = "R3"
    FROST_RISK = "R4"
    SOIL_MOIST_ENOUGH = "R5"
    SOIL_DEPLETED = "R6"


@dataclass(frozen=True)
class LabelingThresholds:
    """Umbrales de una variedad con un sensor de temperatura dado."""

    soil_moisture_saturation_pct: float
    rain_block_mm: float
    forecast_prob_block_pct: float
    cold_guard_c: float
    soil_moisture_trigger_pct: float

    @classmethod
    def from_config(
        cls, config: dict[str, Any], variety: str, temperature_sensor: str
    ) -> "LabelingThresholds":
        """Arma los umbrales desde la sección `labeling` de `irrigation.yaml`.

        La guarda de frío es el umbral de la variedad más el error del sensor
        (`docs/agronomia/umbrales.md`, 2.2). Lanza `ValueError` si la variedad o el
        sensor no están configurados.
        """
        labeling = config["labeling"]
        variety_key = variety.strip().lower()
        cold_by_variety = labeling["cold_block_temp_c"]
        sensor_error = labeling["temperature_sensor_error_c"]
        if variety_key not in cold_by_variety:
            raise ValueError(
                f"Variedad sin umbrales: {variety!r}. Use una de {sorted(cold_by_variety)}."
            )
        if temperature_sensor not in sensor_error:
            raise ValueError(
                f"Sensor de temperatura no soportado: {temperature_sensor!r}. "
                f"Use uno de {sorted(sensor_error)}."
            )
        shared = labeling["shared"]
        return cls(
            soil_moisture_saturation_pct=shared["soil_moisture_saturation_pct"],
            rain_block_mm=shared["rain_block_mm"],
            forecast_prob_block_pct=shared["forecast_prob_block_pct"],
            cold_guard_c=cold_by_variety[variety_key] + sensor_error[temperature_sensor],
            soil_moisture_trigger_pct=shared["soil_moisture_trigger_pct"],
        )

    @classmethod
    def most_conservative(
        cls, config: dict[str, Any], temperature_sensor: str
    ) -> "LabelingThresholds":
        """Umbrales con la guarda de frío más alta de todas las variedades configuradas.

        Es la que se usa para entrenar un solo modelo con Hass, Lorena y Criollo: el bloqueo
        por frío actúa antes del daño en cualquiera de las tres (`docs/ml/etiquetado.md`, 2).
        """
        cold_by_variety = config["labeling"]["cold_block_temp_c"]
        coldest_tolerant = max(cold_by_variety, key=cold_by_variety.get)
        return cls.from_config(config, coldest_tolerant, temperature_sensor)


def label_irrigation(df: pd.DataFrame, thresholds: LabelingThresholds) -> pd.DataFrame:
    """Devuelve una copia de `df` con `irrigation_recommended` (0/1) y `label_rule`.

    Las reglas se evalúan en cascada y gana la primera que se cumple. Solo R6 da 1.
    Lanza `ValueError` si falta una columna o hay filas incompletas: una lectura sin
    datos no se etiqueta, porque el sistema tampoco riega con ella (RF-16, RF-21).
    """
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas para etiquetar: {missing}")
    incomplete = int(df[list(REQUIRED_COLUMNS)].isna().any(axis=1).sum())
    if incomplete:
        raise ValueError(f"{incomplete} filas tienen valores vacíos en {REQUIRED_COLUMNS}")

    conditions = [
        df["soil_moisture_pct"] >= thresholds.soil_moisture_saturation_pct,
        df["precipitation_mm"] >= thresholds.rain_block_mm,
        df["precipitation_probability_pct"] >= thresholds.forecast_prob_block_pct,
        df["air_temperature_c"] <= thresholds.cold_guard_c,
        df["soil_moisture_pct"] > thresholds.soil_moisture_trigger_pct,
    ]
    blocking_rules = [rule.value for rule in list(LabelRule)[:-1]]

    labeled = df.copy()
    labeled[RULE_COLUMN] = np.select(
        conditions, blocking_rules, default=LabelRule.SOIL_DEPLETED.value
    )
    labeled[TARGET] = (labeled[RULE_COLUMN] == LabelRule.SOIL_DEPLETED.value).astype(int)
    return labeled
