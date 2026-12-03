import json
from datetime import UTC, datetime, timedelta

from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.schemas import CommandCreate
from avonitor_core.domains.irrigation.service import ORDER_TIMEOUT, IrrigationService
from avonitor_ingestor.dispatcher import due_messages

NOW = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


def schedule(session_factory, action="start", duration_s=300, at=NOW):
    with session_factory() as session:
        node = DeviceService(session).resolve_node("finca-uts", "nodo-01")
        data = CommandCreate(
            node_id=node.id,
            action=action,
            duration_s=duration_s if action == "start" else None,
            origin="schedule",
        )
        return IrrigationService(session).create_command(data, at)


def test_a_pending_order_goes_to_the_topic_of_its_node_once(session_factory):
    command = schedule(session_factory)
    [(topic, payload)] = due_messages(session_factory, NOW)
    assert topic == "avonitor/v1/finca-uts/nodo-01/cmd/irrigation"
    assert json.loads(payload) == {
        "schema": "irrigation-command.v1",
        "command_id": str(command.command_id),
        "action": "start",
        "duration_s": 300,
        "origin": "schedule",
        "issued_at": "2026-11-21T14:00:00Z",
    }
    assert due_messages(session_factory, NOW + timedelta(seconds=2)) == []


def test_a_stop_carries_no_duration(session_factory):
    schedule(session_factory, "stop")
    [(_, payload)] = due_messages(session_factory, NOW)
    assert "duration_s" not in json.loads(payload)


def test_an_order_without_answer_expires_and_is_not_sent(session_factory):
    command = schedule(session_factory)
    late = NOW + ORDER_TIMEOUT + timedelta(seconds=1)
    assert due_messages(session_factory, late) == []
    with session_factory() as session:
        [expired] = IrrigationService(session).command_history([command.node_id], 1)
    assert expired.end_reason == "expired"
