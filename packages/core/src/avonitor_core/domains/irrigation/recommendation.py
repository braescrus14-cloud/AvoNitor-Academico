"""Decisión de riego de un nodo: lo que dice el modelo y las reglas duras que mandan sobre él.

Las reglas duras (`docs/ml/modelos.md` §7, `docs/agronomia/umbrales.md`, DEC-004 de
`docs/requisitos.md`) vetan el riego digan lo que digan el modelo o el productor:

- **Datos:** sin lecturas en la última hora, con el suelo inválido o sin temperatura (sin
  ella no se descarta una helada), no se recomienda regar (RF-16, RF-21).
- **Sin modelo:** sin modelo vigente en `ai_models`, si la inferencia no responde o si
  responde con otro modelo, no se riega (tarjeta 14) y la recomendación se guarda sin modelo.
- **Helada (R4):** temperatura de la última hora ≤ bloqueo de frío de la variedad más el
  error del DHT22. El bloqueo llega de la inferencia en `variety_cold_block_c`; un modelo
  sin esa feature usa el de la raza antillana, el más alto.
- **Lluvia:** probabilidad de lluvia de las próximas 24 h ≥ 70 % (DEC-004).

Funciones puras: el servicio junta la serie, el modelo y la respuesta de la inferencia.
"""

import logging
import math

from avonitor_core.integrations.inference import IrrigationPrediction

from .inputs import NodeInputs
from .schemas import AiModelRead, RecommendationCreate, Trigger

logger = logging.getLogger(__name__)

# DEC-004: la probabilidad de lluvia ≥ 70 % bloquea el riego, sin umbral de milímetros.
RAIN_BLOCK_PROBABILITY_PCT = 70.0
# Feature con el bloqueo de frío de la variedad (`ml/configs/irrigation.yaml`).
COLD_BLOCK_FEATURE = "variety_cold_block_c"
# Bloqueo de frío si el modelo no trae `variety_cold_block_c`: el de la raza antillana, la
# más sensible (`umbrales.md` §2.2), para que el bloqueo actúe antes en cualquier variedad.
FALLBACK_COLD_BLOCK_C = 4.0
# Exactitud del DHT22 del nodo: la guarda de helada es el umbral más este error
# (`umbrales.md` §2.2: Hass ≤ 2,0 °C se bloquea desde 2,5 °C leídos).
TEMPERATURE_SENSOR_ERROR_C = 0.5
# Las seis features del FDC (`ml/configs/irrigation.yaml`), las que muestra la web.
SUMMARY_FEATURES = (
    "soil_moisture_pct",
    "air_temperature_c",
    "air_humidity_pct",
    "light_detected",
    "precipitation_mm",
    "precipitation_probability_pct",
)
# `precipitation_mm` es la lluvia de las 24 h anteriores a la hora de decisión (`ml/`).
RAIN_WINDOW_HOURS = 24


def rain_blocks(probability_pct: float | None) -> bool:
    """DEC-004: con esta probabilidad de lluvia el riego automático no se hace.

    Lo usan el veto de la recomendación y el estado de riego que ve la pantalla, para que los
    dos digan lo mismo. Sin dato de lluvia no bloquea.
    """
    return probability_pct is not None and probability_pct >= RAIN_BLOCK_PROBABILITY_PCT


def decide(
    series: NodeInputs,
    trigger: Trigger,
    model: AiModelRead | None,
    prediction: IrrigationPrediction | None,
    inference_error: str | None = None,
) -> RecommendationCreate:
    """La recomendación por guardar. `reason` dice la decisión y, primero, la regla que mandó.

    `model` es el vigente en `ai_models`; `prediction`, la respuesta de la inferencia, o
    `None` con `inference_error` si no respondió.
    """
    vetoes = data_vetoes(series)
    usable = model is not None and prediction is not None
    if model is None:
        vetoes.append("no hay un modelo de riego vigente registrado")
    elif prediction is None:
        vetoes.append(f"no hubo inferencia ({inference_error or 'sin respuesta'})")
    elif prediction.model_version != model.version:
        usable = False
        vetoes.append(
            f"la inferencia usa el modelo {prediction.model_version} y el vigente es"
            f" {model.version}"
        )
    elif set(prediction.features) != set(model.features):
        usable = False
        vetoes.append(f"la inferencia no devolvió las features de {model.version}")
    if prediction is not None and usable:
        vetoes += _weather_vetoes(series, prediction)
    inputs = dict(prediction.features) if prediction is not None else summary(series)
    if not usable:
        return RecommendationCreate(
            node_id=series.node_id,
            model_id=None,
            irrigation_recommended=False,
            inputs=inputs,
            trigger=trigger,
            reason=_no_irrigation(vetoes),
        )
    if not math.isclose(prediction.threshold, model.threshold, abs_tol=1e-3):
        logger.warning(
            "La inferencia usa el umbral %s y %s tiene registrado %s: decide el registrado",
            prediction.threshold,
            model.version,
            model.threshold,
        )
    model_says = prediction.probability >= model.threshold
    odds = f"probabilidad {_number(prediction.probability)}, umbral {_number(model.threshold)}"
    if vetoes:
        verdict = "recomendaba" if model_says else "tampoco recomendaba"
        reason = f"{_no_irrigation(vetoes)} El modelo {verdict} regar ({odds})."
    elif model_says:
        reason = f"El modelo recomienda regar ({odds})."
    else:
        reason = f"El modelo no recomienda regar ({odds})."
    return RecommendationCreate(
        node_id=series.node_id,
        model_id=model.id,
        irrigation_recommended=model_says and not vetoes,
        probability=prediction.probability,
        inputs=inputs,
        trigger=trigger,
        reason=reason,
    )


def data_vetoes(series: NodeInputs) -> list[str]:
    """Motivos por los que los datos del nodo en la última hora no sirven para regar."""
    last = series.last
    if series.readings_last_hour == 0:
        return ["el nodo no envió lecturas en la última hora"]
    vetoes = []
    # 0 % es la sonda suelta o fuera del suelo (`modelos.md` §7.1): el YL-100 da su lectura
    # de seco, no una medida del suelo.
    if last.soil_moisture_pct is None or last.soil_moisture_pct <= 0:
        vetoes.append("la lectura de humedad del suelo de la última hora no es válida")
    if last.air_temperature_c is None:
        vetoes.append("no hay temperatura de la última hora para descartar una helada")
    return vetoes


def summary(series: NodeInputs) -> dict[str, float | None]:
    """Las seis features del FDC calculadas por el core, para guardar cuando no hay modelo."""
    last = series.last
    previous = series.hours[-RAIN_WINDOW_HOURS - 1 : -1]
    rains = [row.rain_mm for row in previous if row.rain_mm is not None]
    values = {
        "soil_moisture_pct": last.soil_moisture_pct,
        "air_temperature_c": last.air_temperature_c,
        "air_humidity_pct": last.air_humidity_pct,
        "light_detected": last.light_detected,
        "precipitation_mm": round(sum(rains), 2) if rains else None,
        "precipitation_probability_pct": last.precipitation_probability_pct,
    }
    return {name: values[name] for name in SUMMARY_FEATURES}


def _weather_vetoes(series: NodeInputs, prediction: IrrigationPrediction) -> list[str]:
    vetoes = []
    temperature = series.last.air_temperature_c
    cold_block = prediction.features.get(COLD_BLOCK_FEATURE)
    if cold_block is None or not math.isfinite(cold_block):
        cold_block = FALLBACK_COLD_BLOCK_C
    if temperature is not None and temperature <= cold_block + TEMPERATURE_SENSOR_ERROR_C:
        vetoes.append(
            f"riesgo de helada: {_number(temperature)} °C, bloqueo de la variedad en"
            f" {_number(cold_block)} °C"
        )
    probability = series.last.precipitation_probability_pct
    if rain_blocks(probability):
        vetoes.append(
            f"probabilidad de lluvia de {_number(probability)} % en las próximas 24 h"
            f" (bloquea desde {_number(RAIN_BLOCK_PROBABILITY_PCT)} %)"
        )
    return vetoes


def _no_irrigation(vetoes: list[str]) -> str:
    return f"No se riega: {'; '.join(vetoes)}."


def _number(value: float) -> str:
    """Número para leer en español: coma decimal y sin ceros sobrantes."""
    return f"{value:.2f}".rstrip("0").rstrip(".").replace(".", ",")
