"""Revisión de la calidad de la lectura de un nodo con el detector `quality` (ADR 0013).

Se hace en cada recomendación, con la misma serie horaria que recibe el modelo de riego, y se
guarda junto a ella con la versión del detector. De aquí salen dos cosas: el riego automático
no arranca con la sonda del suelo en falla (`automatic.py`) y el dominio `alerts` crea una
alerta `anomaly` por hallazgo nuevo. Si la inferencia no responde, la recomendación se guarda
sin revisión: el detector solo avisa y no frena nada.
"""

import logging
from collections.abc import Callable

from avonitor_core.integrations.inference import InferenceError, QualityCheck

from .inputs import NodeInputs
from .schemas import ReadingQualityRead

logger = logging.getLogger(__name__)

# Horas de la serie que se mandan: la revisión más larga (la luz) mira 48 h.
QUALITY_WINDOW_H = 72
# Fallas de la sonda del suelo que cambian lo que ve el riego automático. Un salto suelto no
# entra: es una sola lectura y la siguiente hora ya no está.
SOIL_FAULTS = ("soil_stuck", "soil_disconnected", "soil_saturated")


def reading_quality(
    series: NodeInputs, check: Callable[[dict], QualityCheck], node_label: object
) -> ReadingQualityRead | None:
    """Lo que el detector encontró en la última hora de `series`; `None` si no respondió."""
    payload = {"hours": [row.model_dump(mode="json") for row in series.hours[-QUALITY_WINDOW_H:]]}
    try:
        result = check(payload)
    except InferenceError as failure:
        logger.warning("Sin revisión de calidad para el nodo %s: %s", node_label, failure)
        return None
    return ReadingQualityRead.model_validate(result.model_dump())


def soil_fault(quality: ReadingQualityRead | None) -> str | None:
    """La primera falla de la sonda del suelo de la revisión, o `None`."""
    if quality is None:
        return None
    return next((item.check for item in quality.findings if item.check in SOIL_FAULTS), None)
