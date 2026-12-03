import json
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError, OperationalError

from avonitor_core.domains.alerts.models import Alert
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.devices.models import NodeStatus
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.schemas import CommandCreate
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.telemetry.models import RejectedReading, TelemetryReading
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_ingestor.handler import MessageHandler

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts"
EXAMPLE = json.loads((CONTRACTS / "examples" / "telemetry.json").read_text(encoding="utf-8"))
TOPIC = "avonitor/v1/finca-uts/nodo-01/telemetry"
NOW = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


def send(session_factory, payload, topic: str = TOPIC) -> str:
    raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    return MessageHandler(session_factory).handle(topic, raw, NOW)


def rows(session_factory, model):
    with session_factory() as session:
        return list(session.scalars(select(model)))


def test_contract_example_is_stored_with_exact_decimals(session_factory):
    assert send(session_factory, EXAMPLE) == "stored"
    [saved] = rows(session_factory, TelemetryReading)
    assert saved.soil_moisture_pct == Decimal("38.5")
    assert saved.light_detected is True
    assert saved.sensors == EXAMPLE["sensors"]
    assert saved.schema_version == "telemetry.v2"


def test_redelivered_message_is_stored_once(session_factory):
    assert send(session_factory, EXAMPLE) == "stored"
    assert send(session_factory, EXAMPLE) == "duplicate"
    assert len(rows(session_factory, TelemetryReading)) == 1


def test_a_stored_reading_past_a_rule_raises_its_alert_right_away(session_factory):
    # RNF-04: la alerta por umbral no espera la revisión periódica (cada 60 s).
    with session_factory() as session:
        node = DeviceService(session).resolve_node("finca-uts", "nodo-01")
        AlertService(session).add_default_rules(node.farm_id)
    dry = {**EXAMPLE, "ts": NOW.isoformat()}  # suelo en 38,5 %, por debajo de 45 %
    assert send(session_factory, dry) == "stored"
    [alert] = rows(session_factory, Alert)
    assert (alert.kind, alert.node_id) == ("threshold", node.id)
    # El mismo mensaje repetido (o recibido por el otro ingestor) no revisa de nuevo.
    assert send(session_factory, dry) == "duplicate"
    assert len(rows(session_factory, Alert)) == 1


def test_a_failed_threshold_check_keeps_the_reading(session_factory, monkeypatch):
    # La lectura ya está guardada: reintentar el mensaje solo daría un duplicado. La alerta
    # queda para la revisión periódica.
    def database_down(self, node_id, now):
        raise OperationalError("SELECT", {}, Exception("conexión perdida"))

    monkeypatch.setattr(AlertService, "raise_for_reading", database_down)
    assert send(session_factory, EXAMPLE) == "stored"
    assert len(rows(session_factory, TelemetryReading)) == 1


@pytest.mark.parametrize(
    ("payload", "reason", "field"),
    [
        (b"{no es json", "invalid_json", None),
        ({**EXAMPLE, "schema": "telemetry.v1"}, "schema_mismatch", "schema"),
        ({**EXAMPLE, "extra": 1}, "schema_mismatch", "extra"),
        ({**EXAMPLE, "seq": "1284"}, "schema_mismatch", "seq"),
        (
            {**EXAMPLE, "readings": {**EXAMPLE["readings"], "air_temperature_c": 70}},
            "out_of_range",
            "readings.air_temperature_c",
        ),
        ({**EXAMPLE, "node_id": "nodo-02"}, "node_mismatch", "node_id"),
        # El contrato los acepta, pero no caben en BIGINT, NUMERIC(6,3) ni INTEGER.
        ({**EXAMPLE, "seq": 2**63}, "out_of_range", "seq"),
        ({**EXAMPLE, "battery_v": 1000.0}, "out_of_range", "battery_v"),
        ({**EXAMPLE, "rssi_dbm": 2**31}, "out_of_range", "rssi_dbm"),
        # NaN e Infinity no son JSON válido para el contrato y la base no los guarda.
        pytest.param(
            json.dumps(EXAMPLE).replace('"rssi_dbm"', '"battery_v": Infinity, "rssi_dbm"').encode(),
            "schema_mismatch",
            "battery_v",
            id="battery_v-infinity",
        ),
        ({**EXAMPLE, "sensors": {"suelo": float("nan")}}, "schema_mismatch", "sensors.suelo"),
        ({**EXAMPLE, "sensors": {"suelo\x00": 1.0}}, "schema_mismatch", "sensors"),
    ],
)
def test_invalid_messages_are_kept_with_their_reason(session_factory, payload, reason, field):
    assert send(session_factory, payload) == reason
    [rejected] = rows(session_factory, RejectedReading)
    assert (rejected.reason, rejected.field) == (reason, field)
    assert rejected.node_id is not None
    assert not rows(session_factory, TelemetryReading)


def test_unknown_node_is_rejected_without_node(session_factory):
    topic = "avonitor/v1/finca-uts/nodo-99/telemetry"
    assert send(session_factory, {**EXAMPLE, "node_id": "nodo-99"}, topic) == "unknown_node"
    [rejected] = rows(session_factory, RejectedReading)
    assert (rejected.node_id, rejected.mqtt_node_id) == (None, "nodo-99")
    assert rejected.schema_version == "telemetry.v2"
    assert rejected.observed_at is not None


def test_texts_longer_than_their_column_are_rejected_cut(session_factory):
    # Justo un schema_mismatch trae un `schema` de cualquier largo, y `field` una clave.
    long_schema = {**EXAMPLE, "schema": "telemetry." + "v" * 100}
    assert send(session_factory, long_schema) == "schema_mismatch"
    long_key = {**EXAMPLE, "sensors": {"k" * 100: "no es número"}}
    assert send(session_factory, long_key) == "schema_mismatch"
    first, second = rows(session_factory, RejectedReading)
    assert first.schema_version == long_schema["schema"][:30]
    assert second.field == ("sensors." + "k" * 100)[:80]


def test_value_the_database_refuses_is_rejected_with_its_reason(session_factory, monkeypatch):
    def refuse(self, data):
        raise DataError("INSERT", {}, ValueError("numeric field overflow"))

    monkeypatch.setattr(TelemetryService, "record_reading", refuse)
    assert send(session_factory, EXAMPLE) == "out_of_range"
    [rejected] = rows(session_factory, RejectedReading)
    assert rejected.detail == "La base no aceptó el mensaje: ValueError"


def test_database_down_while_saving_is_raised_to_retry(session_factory, monkeypatch):
    def down(self, data):
        raise OperationalError("INSERT", {}, ConnectionError("server closed the connection"))

    monkeypatch.setattr(TelemetryService, "record_reading", down)
    with pytest.raises(OperationalError):
        send(session_factory, EXAMPLE)
    assert not rows(session_factory, RejectedReading)


@pytest.mark.parametrize(
    "topic",
    [
        "avonitor/v1/Finca/nodo-01/telemetry",
        "otro/v1/finca-uts/nodo-01/telemetry",
        # El contrato pide ids de 3 a 40 caracteres; uno más largo no cabe en la tabla.
        f"avonitor/v1/finca-uts/{'n' * 41}/telemetry",
        "avonitor/v1/finca-uts/n1/telemetry",
    ],
)
def test_topic_outside_the_contract_is_only_logged(session_factory, topic):
    assert send(session_factory, EXAMPLE, topic) == "bad_topic"
    assert not rows(session_factory, RejectedReading)


def test_status_and_last_will_update_the_node(session_factory):
    topic = "avonitor/v1/finca-uts/nodo-01/status"
    status = {"schema": "node-status.v1", "online": True, "firmware_version": "1.5.0"}
    assert send(session_factory, status, topic) == "status_stored"
    assert send(session_factory, {"online": False, "schema": "node-status.v1"}, topic) == (
        "status_stored"
    )
    [saved] = rows(session_factory, NodeStatus)
    assert (saved.online, saved.firmware_version) == (False, "1.5.0")


@pytest.mark.parametrize(
    "values",
    [
        {"online": "si"},
        # Válidos para el contrato, pero no caben en VARCHAR(50) ni en BIGINT.
        {"online": True, "firmware_version": "1" * 51},
        {"online": True, "uptime_s": 2**63},
    ],
)
def test_invalid_status_is_not_stored(session_factory, values):
    topic = "avonitor/v1/finca-uts/nodo-01/status"
    assert send(session_factory, {"schema": "node-status.v1", **values}, topic) == (
        "status_rejected"
    )
    assert not rows(session_factory, NodeStatus)


ACK_TOPIC = "avonitor/v1/finca-uts/nodo-01/cmd/irrigation/ack"


def sent_order(session_factory):
    with session_factory() as session:
        node = DeviceService(session).resolve_node("finca-uts", "nodo-01")
        data = CommandCreate(node_id=node.id, action="start", duration_s=300, origin="schedule")
        return IrrigationService(session).create_command(data, NOW)


def ack(command_id, **fields) -> dict:
    body = {
        "schema": "irrigation-command.v1",
        "command_id": str(command_id),
        "action": "start",
        "duration_s": 300,
        "status": "accepted",
    }
    return {key: value for key, value in {**body, **fields}.items() if value is not None}


def latest_order(session_factory, command):
    with session_factory() as session:
        return IrrigationService(session).command_history([command.node_id], 1)[0]


def test_acks_update_the_order_until_it_is_completed(session_factory):
    command = sent_order(session_factory)
    handler = MessageHandler(session_factory)
    done_at = NOW + timedelta(seconds=300)
    accepted = json.dumps(ack(command.command_id)).encode()
    completed = json.dumps(ack(command.command_id, status="completed")).encode()
    assert handler.handle(ACK_TOPIC, accepted, NOW) == "ack_stored"
    assert handler.handle(ACK_TOPIC, completed, done_at) == "ack_stored"
    order = latest_order(session_factory, command)
    assert (order.status, order.end_reason, order.finished_at) == (
        "completed",
        "completed",
        done_at,
    )


@pytest.mark.parametrize(
    ("node", "fields"),
    [
        ("nodo-01", {"status": None}),
        ("nodo-01", {"command_id": uuid.uuid4()}),
        ("nodo-01", {"duration_s": None}),
        ("nodo-01", {"detail": "x" * 201}),
        ("nodo-99", {}),
    ],
    ids=["sin-status", "orden-desconocida", "start-sin-duracion", "detalle-largo", "nodo-99"],
)
def test_invalid_acks_change_nothing(session_factory, node, fields):
    command = sent_order(session_factory)
    topic = f"avonitor/v1/finca-uts/{node}/cmd/irrigation/ack"
    body = ack(fields.pop("command_id", command.command_id), **fields)
    assert send(session_factory, body, topic) == "ack_rejected"
    assert send(session_factory, b"no es json", ACK_TOPIC) == "ack_rejected"
    assert latest_order(session_factory, command).status == "pending"
