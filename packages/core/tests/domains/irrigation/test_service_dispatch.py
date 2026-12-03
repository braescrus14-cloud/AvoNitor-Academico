"""Envío de órdenes por el ingestor y registro de los acks (ADR 0008)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core.domains.devices.schemas import NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.models import IrrigationCommand, IrrigationNodeSettings
from avonitor_core.domains.irrigation.schemas import CommandAck, CommandCreate
from avonitor_core.domains.irrigation.service import (
    ORDER_TIMEOUT,
    IrrigationService,
    UnknownCommandError,
)

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


@pytest.fixture
def online(session, node):
    DeviceService(session).update_status(node.id, NodeStatusUpdate(online=True, received_at=NOW))
    session.add(IrrigationNodeSettings(node_id=node.id, nominal_flow_lpm=6))
    session.commit()
    return node


def order(session, node, user, action="start", duration_s=600, at=NOW):
    data = CommandCreate(
        node_id=node.id,
        action=action,
        duration_s=duration_s if action == "start" else None,
        origin="manual",
        requested_by=user.id,
    )
    return IrrigationService(session).create_command(data, at)


def ack(command, status, at, detail=None):
    return CommandAck(command_id=command.command_id, status=status, detail=detail, received_at=at)


def test_an_order_is_sent_once(session, online, user):
    command = order(session, online, user)
    service = IrrigationService(session)
    [sent] = service.claim_commands_to_send(NOW)
    assert sent.command_id == command.command_id
    assert session.get(IrrigationCommand, command.command_id).sent_at is not None
    assert service.claim_commands_to_send(NOW + timedelta(seconds=5)) == []


def test_an_order_too_old_is_not_sent_and_expires(session, online, user):
    command = order(session, online, user)
    service = IrrigationService(session)
    late = NOW + ORDER_TIMEOUT + timedelta(seconds=1)
    assert service.claim_commands_to_send(late) == []
    [expired] = service.expire_unanswered(late)
    assert (expired.command_id, expired.end_reason, expired.finished_at) == (
        command.command_id,
        "expired",
        late,
    )
    assert service.active_command(online.id, late) is None


def test_a_sent_order_without_ack_expires_counting_from_the_send(session, online, user):
    order(session, online, user)
    service = IrrigationService(session)
    sent_at = NOW + timedelta(minutes=1)
    service.claim_commands_to_send(sent_at)
    assert service.expire_unanswered(sent_at + ORDER_TIMEOUT - timedelta(seconds=1)) == []
    assert len(service.expire_unanswered(sent_at + ORDER_TIMEOUT + timedelta(seconds=1))) == 1


def test_a_stop_without_ack_is_never_closed(session, online, user):
    order(session, online, user, "stop")
    late = NOW + ORDER_TIMEOUT * 2
    assert IrrigationService(session).expire_unanswered(late) == []


def test_completed_closes_the_irrigation_with_its_liters(session, online, user):
    command = order(session, online, user, duration_s=300)
    service = IrrigationService(session)
    service.record_ack(online.id, ack(command, "accepted", NOW + timedelta(seconds=2)))
    done = service.record_ack(online.id, ack(command, "completed", NOW + timedelta(seconds=302)))
    # 300 s × 6 L/min.
    assert (done.status, done.end_reason, done.water_volume_l) == ("completed", "completed", 30.0)
    assert done.water_volume_source == "estimated"
    # Un completed repetido por QoS 1 no vuelve a cerrar nada.
    again = service.record_ack(online.id, ack(command, "completed", NOW + timedelta(seconds=400)))
    assert again.finished_at == NOW + timedelta(seconds=302)


def test_a_rejected_start_is_closed_without_water(session, online, user):
    command = order(session, online, user)
    refused = IrrigationService(session).record_ack(
        online.id, ack(command, "rejected", NOW, "busy")
    )
    assert (refused.status, refused.detail, refused.end_reason) == ("rejected", "busy", "rejected")
    assert refused.water_volume_l is None


def test_a_confirmed_stop_ends_the_running_irrigation(session, online, user):
    start = order(session, online, user, duration_s=600)
    service = IrrigationService(session)
    service.record_ack(online.id, ack(start, "accepted", NOW))
    stop = order(session, online, user, "stop", at=NOW + timedelta(minutes=2))
    service.record_ack(online.id, ack(stop, "completed", NOW + timedelta(minutes=2)))
    [closed] = [c for c in service.command_history([online.id], 5) if c.action == "start"]
    assert (closed.end_reason, closed.water_volume_l) == ("stopped_by_user", 12.0)
    assert service.active_command(online.id, NOW + timedelta(minutes=3)) is None


def test_a_node_cannot_confirm_orders_of_another_node(session, nodes, user):
    node, other = nodes
    command = order(session, node, user)
    service = IrrigationService(session)
    with pytest.raises(UnknownCommandError):
        service.record_ack(other.id, ack(command, "completed", NOW))
    unknown = CommandAck(command_id=uuid.uuid4(), status="accepted", received_at=NOW)
    with pytest.raises(UnknownCommandError):
        service.record_ack(node.id, unknown)
    assert service.command_history([node.id], 5)[0].status == "pending"


def test_command_totals_count_starts_completions_and_liters(session, online, user):
    service = IrrigationService(session)
    done = order(session, online, user, duration_s=300)
    service.record_ack(online.id, ack(done, "accepted", NOW + timedelta(seconds=2)))
    service.record_ack(online.id, ack(done, "completed", NOW + timedelta(seconds=302)))
    refused = order(session, online, user, at=NOW + timedelta(minutes=10))
    service.record_ack(online.id, ack(refused, "rejected", NOW + timedelta(minutes=10)))
    order(session, online, user, "stop", at=NOW + timedelta(minutes=11))
    order(session, online, user, at=NOW + timedelta(days=2))
    totals = service.command_totals([online.id], NOW, NOW + timedelta(hours=1))
    # Dos riegos (la parada no cuenta) y 30 L del que terminó (300 s × 6 L/min).
    assert (totals.count, totals.completed, totals.water_l) == (2, 1, 30.0)
    empty = service.command_totals([uuid.uuid4()], NOW, NOW + timedelta(hours=1))
    assert (empty.count, empty.completed, empty.water_l) == (0, 0, 0.0)
    assert service.command_totals([], NOW, NOW).count == 0
