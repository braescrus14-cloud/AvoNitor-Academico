"""Toma del core las órdenes de riego por enviar y arma el tópico y el mensaje de cada una.

Sin reglas propias (ADR 0008): qué orden sale, cuándo vence y el bloqueo para no enviarla dos
veces los decide `IrrigationService`. `main.py` publica lo que devuelve `due_messages`.
"""

import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session

from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import CommandRead
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_ingestor.messages import IrrigationCommandV1
from avonitor_ingestor.topics import command_topic

log = logging.getLogger("avonitor.ingestor")


def command_payload(command: CommandRead) -> bytes:
    """La orden como `irrigation-command.v1`, sin los campos que solo lleva el ack."""
    message = IrrigationCommandV1(
        schema="irrigation-command.v1",
        command_id=command.command_id,
        action=command.action,
        duration_s=command.duration_s,
        origin=command.origin,
        issued_at=command.issued_at,
    )
    return message.model_dump_json(by_alias=True, exclude_none=True).encode()


def due_messages(session_factory: Callable[[], Session], now: datetime) -> list[tuple[str, bytes]]:
    """Vence las órdenes sin respuesta y devuelve `(tópico, mensaje)` de las que hay que enviar.

    Las órdenes devueltas ya quedaron marcadas como enviadas: si publicarlas falla, vencen.
    """
    with session_factory() as session:
        service = IrrigationService(session)
        for expired in service.expire_unanswered(now):
            log.warning("Orden %s vencida: el nodo no respondió a tiempo", expired.command_id)
        commands = service.claim_commands_to_send(now)
        if not commands:
            return []
        devices = DeviceService(session)
        farm_ids = {farm.id: farm.mqtt_farm_id for farm in FarmService(session).list_farms()}
        messages = []
        for command in commands:
            node = devices.get_node(command.node_id)
            topic = command_topic(farm_ids[node.farm_id], node.mqtt_node_id)
            messages.append((topic, command_payload(command)))
        return messages
