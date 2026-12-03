"""Qué alerta corresponde a cada condición (RF-12, RF-13, CU-07, CU-12). Funciones puras: no
leen la base.

Los textos se escriben para el agricultor, sin términos técnicos: qué pasó, en qué nodo, desde
cuándo, qué significa y qué hacer (`wording.py`).
"""

import operator
from datetime import datetime, timedelta

from avonitor_core.domains.devices.schemas import NodeRead, NodeStatusRead
from avonitor_core.domains.irrigation.commands import FARM_TIMEZONE
from avonitor_core.domains.irrigation.schemas import CommandRead
from avonitor_core.domains.telemetry.schemas import TelemetryReadingRead
from avonitor_core.utc import as_utc

from .schemas import AlertRuleRead, NewAlert
from .wording import duration_words, moment_text, threshold_text

SECONDS_PER_MINUTE = 60
# RF-21 y `requisitos.md` §5: un nodo que no manda datos en más de 10 min genera una alerta,
# aunque siga conectado (por ejemplo, un sensor trabado).
MAX_SILENCE = timedelta(minutes=10)
# Cuánto debe seguir desconectado un nodo (Last Will) para avisar. El 25 y 26-11 el nodo real
# se reconectó al broker 4 veces en una noche, en segundos cada vez: avisar al instante
# llenaba la bandeja de alertas «desconectado» de un nodo que nunca dejó de mandar datos.
OFFLINE_GRACE = timedelta(minutes=3)
# Cómo se nombra cada variable de `alert_rules.metric_key` en el texto de la alerta.
METRICS = {
    "soil_moisture_pct": ("humedad del suelo", "%"),
    "air_temperature_c": ("temperatura del aire", "°C"),
    "air_humidity_pct": ("humedad del aire", "%"),
}
# Rango físico de cada variable (`contracts/schemas/telemetry.v2.json` y `ReadingValues`): un
# umbral fuera de él nunca se cruzaría y la regla quedaría muerta sin que nadie lo note.
METRIC_LIMITS = {
    "soil_moisture_pct": (0, 100),
    "air_temperature_c": (-20, 60),
    "air_humidity_pct": (0, 100),
}
COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
# Lo contrario de cada operador: la variable volvió a la normalidad.
RECOVERED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<"}
# Motivo de fin de un riego que pide atención → (severidad, qué pasó, qué hacer). `completed`
# y `stopped_by_user` son finales normales; `rain` es una decisión del sistema, no una falla.
FAILED_IRRIGATION = {
    "expired": (
        "warning",
        "no recibió la orden de riego",
        "El nodo no respondió a tiempo y no se regó. Revise que esté encendido y con señal de "
        "Wi-Fi; después puede pedir el riego otra vez.",
    ),
    "rejected": (
        "warning",
        "no pudo empezar el riego",
        "El nodo recibió la orden, pero no abrió la válvula. Si vuelve a pasar, revise el nodo.",
    ),
    "safety_timeout": (
        "critical",
        "cortó el riego por seguridad",
        "El nodo cerró la válvula al cumplirse el tiempo máximo permitido, para no inundar el "
        "lote. Revise que la válvula cierre bien.",
    ),
    "node_offline": (
        "critical",
        "cortó el riego al perder la conexión",
        "Por seguridad, el nodo cerró la válvula cuando se quedó sin señal. Revise el Wi-Fi del "
        "nodo y, si hace falta, pida el riego de nuevo.",
    ),
    "invalid_readings": (
        "critical",
        "cortó el riego por lecturas dudosas",
        "La sonda del suelo dio valores que no tienen sentido y el nodo prefirió parar. Revise "
        "que la sonda esté bien enterrada y conectada.",
    ),
    "failed": (
        "critical",
        "no pudo completar el riego",
        "Revise que el nodo esté encendido y que la válvula abra y cierre bien.",
    ),
}


def local_time(moment: datetime) -> str:
    """`21/11 09:28`, en la hora de la finca."""
    return as_utc(moment).astimezone(FARM_TIMEZONE).strftime("%d/%m %H:%M")


def down_since(
    status: NodeStatusRead | None, last_reading_at: datetime | None, now: datetime
) -> datetime | None:
    """Desde cuándo el nodo no cumple: desconectado (Last Will) hace más de `OFFLINE_GRACE` o
    sin datos por más de `MAX_SILENCE`. `None` si está bien, si se acaba de desconectar (puede
    ser una reconexión de segundos) o si nunca mandó nada (recién instalado)."""
    if status is not None and not status.online:
        since = as_utc(status.received_at)
        return since if as_utc(now) - since >= OFFLINE_GRACE else None
    if last_reading_at is not None and as_utc(now) - as_utc(last_reading_at) > MAX_SILENCE:
        return as_utc(last_reading_at)
    return None


def back_since(
    status: NodeStatusRead | None, last_reading_at: datetime | None, now: datetime
) -> datetime | None:
    """Desde cuándo el nodo volvió: conectado y con una lectura de hace menos de
    `MAX_SILENCE`. `None` si sigue caído: desconectado (aunque sea hace segundos) o callado."""
    if status is not None and not status.online:
        return None
    if last_reading_at is None or as_utc(now) - as_utc(last_reading_at) > MAX_SILENCE:
        return None
    return as_utc(last_reading_at)


def recovered_note(moment: datetime) -> str:
    """Lo que se agrega a una alerta de desconexión que se cerró sola."""
    return f" Se cerró sola {moment_text(moment)}, cuando el nodo volvió a mandar datos."


def silent_alert(node: NodeRead, last_reading_at: datetime) -> NewAlert:
    """Alerta de un nodo conectado que dejó de mandar lecturas."""
    return NewAlert(
        farm_id=node.farm_id,
        node_id=node.id,
        kind="node_offline",
        severity="critical",
        title=f"{node.name} no está mandando datos",
        description=(
            f"Desde {moment_text(last_reading_at)} el nodo no manda lecturas, aunque sigue "
            "conectado. Puede que un sensor se haya trabado: reinicie el nodo y, si sigue igual, "
            "revise los cables de los sensores."
        ),
    )


def offline_alert(node: NodeRead, status: NodeStatusRead) -> NewAlert | None:
    """Alerta de nodo desconectado si su último estado dice `online=false` (Last Will)."""
    if status.online:
        return None
    return NewAlert(
        farm_id=node.farm_id,
        node_id=node.id,
        kind="node_offline",
        severity="critical",
        title=f"{node.name} se desconectó",
        description=(
            f"Desde {moment_text(status.received_at)} el nodo no se comunica: mientras tanto no "
            "llegan sus lecturas ni se le pueden enviar riegos. Revise que tenga corriente y "
            "señal de Wi-Fi."
        ),
    )


def irrigation_alert(node: NodeRead, command: CommandRead) -> NewAlert | None:
    """Alerta de un riego que terminó mal, o `None` si terminó normal o sigue en curso."""
    failure = FAILED_IRRIGATION.get(command.end_reason or "")
    if failure is None:
        return None
    severity, what, advice = failure
    reason = f" Detalle que mandó el nodo: {command.detail}." if command.detail else ""
    return NewAlert(
        farm_id=node.farm_id,
        node_id=node.id,
        command_id=command.command_id,
        kind="irrigation_failed",
        severity=severity,
        title=f"{node.name} {what}",
        description=(
            f"{moment_text(command.issued_at).capitalize()} se pidió un riego de "
            f"{duration_words(command.duration_s or 0)}. {advice}{reason}"
        ),
    )


def crossed_value(rule: AlertRuleRead, reading: TelemetryReadingRead) -> float | None:
    """El valor de la lectura si cruza la regla, o `None` si está bien o no se midió."""
    value = getattr(reading, rule.metric_key)
    if value is None or not COMPARE[rule.operator](float(value), rule.threshold_value):
        return None
    return float(value)


def spanish_number(value: float, decimals: int | None = None) -> str:
    """Número con coma decimal, como el resto de la interfaz (`36,1`). Sin `decimals`, sin
    ceros de sobra (`45`, `7,5`)."""
    text = f"{value:.{decimals}f}" if decimals is not None else f"{value:g}"
    return text.replace(".", ",")


def threshold_alert(
    node: NodeRead, rule: AlertRuleRead, value: float, reading: TelemetryReadingRead
) -> NewAlert:
    """Alerta de una lectura que cruzó la regla, con el valor, la hora y el umbral."""
    _, unit = METRICS[rule.metric_key]
    return NewAlert(
        farm_id=node.farm_id,
        node_id=node.id,
        rule_id=rule.id,
        kind="threshold",
        severity=rule.severity,
        title=f"{rule.name} en {node.name}",
        description=threshold_text(
            rule.metric_key,
            falling=rule.operator in ("<", "<="),
            node=node.name,
            value=f"{spanish_number(value, 1)} {unit}",
            limit=f"{spanish_number(float(rule.threshold_value))} {unit}",
            moment=reading.observed_at,
            key=(node.id, rule.id, local_time(reading.observed_at)),
        ),
    )
