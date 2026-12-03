"""Alertas `anomaly`: lo que el detector `quality` encontró en las lecturas de un nodo.

El texto es para quien trabaja en la finca: sin el nombre del modelo ni términos técnicos. La
versión del detector va aparte, en `model_version`.

La revisión la hace la recomendación de riego cada 30 min y queda guardada con ella
(`irrigation/quality.py`); aquí se pasa a una alerta para la persona, con qué revisó el
detector, en qué números se basa y qué hacer. En el piloto solo avisan y se marcan «a revisar»
(ADR 0013): quien la revise responde «¿Fue correcta?».

Funciones puras: no leen la base.
"""

from collections.abc import Sequence
from datetime import datetime

from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.irrigation.schemas import (
    QualityFindingRead,
    RecommendationQualityRead,
    RecommendationRead,
)
from avonitor_core.utc import as_utc

from .rules import spanish_number
from .schemas import NewAlert
from .wording import plural

# Título, qué se vio y qué hacer, en palabras de la finca. `{…}` sale de `evidence`; `{hours}`
# llega ya como «1 hora» u «8 horas». Lo de «el riego automático no riega solo» vale solo para
# las fallas de `irrigation/quality.py` (`SOIL_FAULTS`), que frenan `automatic.py`.
TEXTS = {
    "soil_stuck": (
        "La sonda del suelo parece trabada",
        "La humedad del suelo marca {soil_moisture_pct} % sin moverse desde hace {hours}, y un "
        "suelo real siempre cambia un poco.",
        "Revise que la sonda siga enterrada y bien conectada. Mientras tanto, el riego "
        "automático no riega solo en este nodo; el riego desde la app sigue disponible.",
    ),
    "soil_disconnected": (
        "La sonda del suelo parece desconectada",
        "La humedad del suelo marca 0 % desde hace {hours}. Eso suele pasar cuando la sonda se "
        "suelta o queda fuera de la tierra.",
        "Revise el cable y el conector de la sonda y que esté enterrada. Mientras tanto, el "
        "riego automático no riega solo en este nodo.",
    ),
    "soil_saturated": (
        "La sonda del suelo marca 100 % todo el tiempo",
        "La humedad del suelo marca 100 % desde hace {hours}. Una lluvia fuerte lo explica por "
        "unas horas, pero tanto tiempo suele ser la sonda dentro de agua o mal ajustada.",
        "Si no hay charcos, revise la sonda: puede necesitar un nuevo ajuste (calibración). "
        "Mientras tanto, el riego automático no riega solo en este nodo.",
    ),
    "soil_jump": (
        "Cambio brusco en la humedad del suelo",
        "La humedad del suelo pasó de {from_pct} % a {to_pct} % en una hora, y AvoNitor no "
        "tiene registrada lluvia ni riego en ese momento.",
        "Si regaron a mano o cayó agua cerca de la sonda, todo está bien: responda «No» abajo. "
        "Si nadie regó, revise que la sonda y su cable estén firmes.",
    ),
    "light_never": (
        "El sensor de luz no está viendo el día",
        "En los dos últimos días el sensor de luz no detectó luz al mediodía (de 10 a. m. a "
        "2 p. m.).",
        "Revise que nada lo tape (hojas, barro o la misma caja del nodo). Si está despejado, "
        "puede necesitar ajuste.",
    ),
    "light_at_night": (
        "El sensor de luz detecta luz de noche",
        "En las dos últimas noches el sensor de luz marcó luz entre las 12 y las 4 a. m.",
        "Revise si hay una lámpara o un reflector cerca del nodo. Si no, el sensor puede "
        "necesitar ajuste.",
    ),
    "air_sensor_missing": (
        "El sensor del aire no responde",
        "Llegan los datos del suelo, pero desde hace {hours} no llegan la temperatura ni la "
        "humedad del aire.",
        "Revise el cable del sensor de temperatura y humedad. Reiniciar el nodo a veces lo "
        "soluciona.",
    ),
}
# Una revisión hecha hace más que esto ya no se pasa a alerta: el nodo cambió o dejó de reportar.
FRESH_FOR_S = 2 * 60 * 60


def _evidence_text(evidence: dict[str, float]) -> dict[str, str]:
    """Los números de `evidence` como se escriben en Colombia: «8 horas», 43,2 %."""
    return {
        key: plural(round(value), "hora", "horas") if key == "hours" else spanish_number(value, 1)
        for key, value in evidence.items()
    }


def anomaly_alert(node: NodeRead, finding: QualityFindingRead, model_version: str) -> NewAlert:
    """La alerta de un hallazgo, con su texto y lo que se debe revisar."""
    title, seen, action = TEXTS.get(
        finding.check,
        ("Lectura dudosa", "La revisión automática encontró una lectura que no cuadra.", ""),
    )
    try:
        seen = seen.format(**_evidence_text(finding.evidence))
    except KeyError:
        seen = seen.split("{")[0].rstrip(" ,") + "."
    return NewAlert(
        farm_id=node.farm_id,
        node_id=node.id,
        kind="anomaly",
        severity=finding.severity,
        title=f"{title} en {node.name}",
        description=f"{seen} {action}".strip(),
        check_key=finding.check,
        model_version=model_version,
        evidence=finding.evidence,
    )


# Las dos sirven: la revisión periódica lee solo la calidad (`latest_quality`).
Reviewed = RecommendationRead | RecommendationQualityRead


def recovered(check: str, later: Sequence[Reviewed]) -> bool:
    """Si alguna revisión de `later` se hizo sin encontrar `check`: la falla terminó y volver a
    encontrarla es un episodio nuevo."""
    return any(
        item.quality is not None and all(found.check != check for found in item.quality.findings)
        for item in later
    )


def is_fresh(recommendation: Reviewed, now: datetime) -> bool:
    """Si la revisión de esa recomendación es reciente como para avisar."""
    return (as_utc(now) - as_utc(recommendation.created_at)).total_seconds() <= FRESH_FOR_S
