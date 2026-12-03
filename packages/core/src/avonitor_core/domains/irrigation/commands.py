"""Estado de una orden de riego según los acks del nodo (`irrigation-command.v1`).

Funciones puras: el servicio lee las órdenes y sus eventos y aquí se decide qué estado tienen
y si el riego sigue en curso.
"""

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from .models import IrrigationCommand, IrrigationCommandEvent
from .schemas import CommandRead, CommandStatus

# Las fincas están en Santander (Colombia): UTC-5 todo el año, sin horario de verano. Con
# él se cuenta el agua de «hoy» desde la medianoche de la finca y no desde la de UTC.
FARM_TIMEZONE = timezone(timedelta(hours=-5))
SECONDS_PER_MINUTE = 60

# Del más avanzado al menos: con QoS 1 un `accepted` reenviado puede llegar después del
# `completed`, y la orden no debe volver a quedar en curso.
_PRECEDENCE: tuple[CommandStatus, ...] = ("completed", "rejected", "accepted")


def ack_state(events: Sequence[IrrigationCommandEvent]) -> tuple[CommandStatus, str | None]:
    """Estado de la orden (`pending` sin acks) y el `detail` del último ack de ese estado."""
    for status in _PRECEDENCE:
        found = [event for event in events if event.status == status]
        if found:
            return status, found[-1].detail
    return "pending", None


def started_at(command: IrrigationCommand, events: Sequence[IrrigationCommandEvent]) -> datetime:
    """Inicio del riego: el primer `accepted`, o `issued_at` mientras siga `pending`."""
    accepted = [as_utc(e.received_at) for e in events if e.status == "accepted"]
    return min(accepted) if accepted else as_utc(command.issued_at)


def ends_at(command: IrrigationCommand, events: Sequence[IrrigationCommandEvent]) -> datetime:
    """Cuándo corta el nodo el relé si nadie lo apaga antes: inicio más `duration_s`."""
    return started_at(command, events) + timedelta(seconds=command.duration_s)


def liters_so_far(
    command: IrrigationCommand,
    events: Sequence[IrrigationCommandEvent],
    now: datetime,
    nominal_flow_lpm: float | None,
) -> float | None:
    """Litros estimados del riego en curso: tiempo con la válvula abierta × caudal nominal.

    `None` sin caudal nominal (no se inventan litros) y 0 mientras el nodo no la acepte.
    """
    if nominal_flow_lpm is None:
        return None
    if not any(e.status == "accepted" for e in events):
        return 0.0
    elapsed = as_utc(now) - started_at(command, events)
    seconds = min(max(elapsed.total_seconds(), 0.0), float(command.duration_s))
    return round(seconds * nominal_flow_lpm / SECONDS_PER_MINUTE, 3)


def farm_day_start(now: datetime) -> datetime:
    """Medianoche de hoy en la finca, en UTC."""
    local = as_utc(now).astimezone(FARM_TIMEZONE)
    return as_utc(local.replace(hour=0, minute=0, second=0, microsecond=0))


def is_running(
    command: IrrigationCommand, events: Sequence[IrrigationCommandEvent], now: datetime
) -> bool:
    """Si el `start` sigue regando o por empezar en `now`.

    No cuenta si está cerrado, si el nodo lo rechazó o lo completó, ni si ya pasó su duración
    desde el primer `accepted` (o desde `issued_at` mientras siga `pending`): el nodo corta el
    relé al cumplirla aunque el ack no llegue.
    """
    if command.action != "start" or command.finished_at is not None:
        return False
    status, _ = ack_state(events)
    if status in ("completed", "rejected"):
        return False
    return ends_at(command, events) > as_utc(now)


def close(
    command: IrrigationCommand,
    events: Sequence[IrrigationCommandEvent],
    finished_at: datetime,
    end_reason: str,
    nominal_flow_lpm: float | None,
) -> None:
    """Cierra el `start` con su fin real, el motivo y los litros estimados (RF-14, RF-17).

    Hay litros solo si el nodo aceptó (la válvula se abrió) y el nodo tiene caudal nominal.
    El fin nunca queda antes de la emisión, como exige el CHECK de la tabla.
    """
    finished_at = max(as_utc(finished_at), as_utc(command.issued_at))
    command.finished_at, command.end_reason = finished_at, end_reason
    opened = any(e.status == "accepted" for e in events)
    liters = liters_so_far(command, events, finished_at, nominal_flow_lpm) if opened else None
    if liters is not None:
        command.water_volume_l = Decimal(str(liters))
        command.water_volume_source = "estimated"


def command_read(
    command: IrrigationCommand, events: Sequence[IrrigationCommandEvent]
) -> CommandRead:
    """La orden con el estado que dan sus acks."""
    status, detail = ack_state(events)
    return CommandRead(
        command_id=command.command_id,
        node_id=command.node_id,
        recommendation_id=command.recommendation_id,
        requested_by=command.requested_by,
        action=command.action,
        duration_s=command.duration_s,
        origin=command.origin,
        issued_at=as_utc(command.issued_at),
        status=status,
        detail=detail,
        finished_at=None if command.finished_at is None else as_utc(command.finished_at),
        end_reason=command.end_reason,
        water_volume_l=as_float(command.water_volume_l),
        water_volume_source=command.water_volume_source,
    )
