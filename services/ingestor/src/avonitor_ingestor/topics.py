"""Tópicos MQTT según contracts/mqtt-topics.md."""

import re

PREFIX = "avonitor/v1"
TELEMETRY = f"{PREFIX}/+/+/telemetry"
STATUS = f"{PREFIX}/+/+/status"
IRRIGATION_ACK = f"{PREFIX}/+/+/cmd/irrigation/ack"
SUBSCRIPTIONS = (TELEMETRY, STATUS, IRRIGATION_ACK)

# El contrato pide ids en minúsculas con guiones (`finca-uts`, `nodo-01`) de 3 a 40
# caracteres (`^[a-z0-9-]{3,40}$`, `modelo-datos.md`). Validarlos evita que un id con `/`,
# `+` o `#` publique la orden en otro nodo o en un comodín, y que uno de más de 40 no quepa
# en `rejected_readings`.
_ID_PATTERN = re.compile(r"(?=.{3,40}$)[a-z0-9]+(?:-[a-z0-9]+)*")


def parse(topic: str) -> tuple[str, str, str]:
    """`avonitor/v1/finca-uts/nodo-01/telemetry` → ('finca-uts', 'nodo-01', 'telemetry')."""
    parts = topic.split("/")
    if len(parts) < 5 or "/".join(parts[:2]) != PREFIX:
        raise ValueError(f"Tópico fuera del contrato: {topic}")
    return parts[2], parts[3], "/".join(parts[4:])


def is_contract_id(value: str) -> bool:
    """Dice si un `{farm}` o `{node}` del tópico cumple el formato del contrato."""
    return _ID_PATTERN.fullmatch(value) is not None


def command_topic(farm_id: str, node_id: str) -> str:
    """Tópico donde el ingestor publica las órdenes de riego de un nodo.

    `('finca-uts', 'nodo-01')` → `avonitor/v1/finca-uts/nodo-01/cmd/irrigation`.
    Lanza `ValueError` si algún id no cumple el formato del contrato.
    """
    for value in (farm_id, node_id):
        if not is_contract_id(value):
            raise ValueError(f"Id fuera del contrato para un tópico: {value!r}")
    return f"{PREFIX}/{farm_id}/{node_id}/cmd/irrigation"
