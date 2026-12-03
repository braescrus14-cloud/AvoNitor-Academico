import base64
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.config import CoreSettings
from avonitor_core.domains.devices.connection import (
    CODE_PREFIX,
    ConnectionNotConfiguredError,
    NodeConnectionService,
)
from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService, NodeNotFoundError
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import (
    RejectedReadingCreate,
    TelemetryReadingCreate,
)
from avonitor_core.domains.telemetry.service import TelemetryService

NOW = datetime(2026, 11, 24, 15, 0, tzinfo=UTC)
CA = "-----BEGIN CERTIFICATE-----\nMIIBszCCAVmgAwIBAgIU\n-----END CERTIFICATE-----"
BROKER = CoreSettings(node_mqtt_host="avonitor.emqxsl.com", node_mqtt_ca_cert=CA)


def decode(code: str) -> list[str]:
    """Lo que hace el portal del nodo (`connection_code.cpp`), para comprobar el formato."""
    assert code.startswith(CODE_PREFIX)
    body = code.removeprefix(CODE_PREFIX)
    text = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode()
    return text.split("\n", 6)


@pytest.fixture
def node(session):
    farms = FarmService(session)
    farm = farms.create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1"),
            longitude=Decimal("-73.1"),
        )
    )
    plot = farms.add_plot("finca-uts", PlotCreate(name="Lote 1"))
    data = NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id="nodo-01", name="Nodo 01")
    return DeviceService(session).register_node(data)


def test_the_code_carries_everything_the_portal_asks_with_a_new_password(session, node):
    service = NodeConnectionService(session, BROKER)
    first = service.prepare("finca-uts", "nodo-01", NOW)
    second = service.prepare("finca-uts", "nodo-01", NOW)

    assert decode(first.code) == [
        "avonitor.emqxsl.com",
        "8883",
        "nodo-01",
        first.password,
        "finca-uts",
        "nodo-01",
        CA,
    ]
    assert (first.username, first.tls, first.broker_port) == ("nodo-01", True, 8883)
    assert len(first.password) == 32 and first.password != second.password
    # Sin `=` ni `+` ni `/`: se pega igual en cualquier celular.
    assert set(first.code[len(CODE_PREFIX) :]) <= set(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    )


def test_the_local_broker_goes_without_tls_nor_certificate(session, node):
    local = CoreSettings(node_mqtt_host="192.168.0.15", node_mqtt_port=1883, node_mqtt_ca_cert=CA)
    prepared = NodeConnectionService(session, local).prepare("finca-uts", "nodo-01", NOW)
    assert prepared.tls is False
    assert decode(prepared.code)[1::5] == ["1883", ""]


@pytest.mark.parametrize(
    ("config", "missing"),
    [
        (CoreSettings(node_mqtt_host=""), "NODE_MQTT_HOST"),
        (CoreSettings(node_mqtt_host="avonitor.emqxsl.com", node_mqtt_ca_cert=""), "CA_CERT"),
    ],
)
def test_without_the_broker_data_there_is_no_code(session, node, config, missing):
    with pytest.raises(ConnectionNotConfiguredError, match=missing):
        NodeConnectionService(session, config).prepare("finca-uts", "nodo-01", NOW)


def test_a_node_of_another_farm_has_no_code(session, node):
    with pytest.raises(NodeNotFoundError):
        NodeConnectionService(session, BROKER).prepare("finca-dos", "nodo-01", NOW)
    with pytest.raises(NodeNotFoundError):
        NodeConnectionService(session, BROKER).check("finca-uts", "nodo-09", None, NOW)


def status(session, node, online: bool, at: datetime) -> None:
    DeviceService(session).update_status(
        node.id, NodeStatusUpdate(online=online, received_at=at, observed_at=at)
    )


def reading(session, node, at: datetime, rssi_dbm: int = -60, **values) -> None:
    measured = {"soil_moisture_pct": 40, "air_temperature_c": 24, "air_humidity_pct": 70}
    TelemetryService(session).record_reading(
        TelemetryReadingCreate(
            node_id=node.id,
            observed_at=at,
            received_at=at,
            seq=1,
            rssi_dbm=rssi_dbm,
            light_detected=True,
            schema_version="telemetry.v2",
            **{**measured, **values},
        )
    )


def steps(check) -> dict[str, str]:
    return {step.key: step.status for step in check.steps}


def test_the_check_goes_step_by_step_from_waiting_to_ok(session, node):
    service = NodeConnectionService(session, BROKER)
    since = NOW - timedelta(minutes=3)
    # Lo que llegó antes de preparar el código no cuenta.
    status(session, node, True, since - timedelta(hours=1))
    waiting = service.check("finca-uts", "nodo-01", since, NOW)
    assert waiting.status == "waiting"
    assert set(steps(waiting).values()) == {"waiting"}

    status(session, node, True, NOW - timedelta(minutes=2))
    connected = service.check("finca-uts", "nodo-01", since, NOW)
    assert steps(connected) == {
        "server": "ok",
        "reading": "waiting",
        "sensors": "waiting",
        "signal": "waiting",
    }
    assert "NTP" in connected.steps[1].detail

    reading(session, node, NOW - timedelta(minutes=1))
    done = service.check("finca-uts", "nodo-01", since, NOW)
    assert done.status == "ok" and done.rssi_dbm == -60


def test_the_check_says_what_failed(session, node):
    service = NodeConnectionService(session, BROKER)
    since = NOW - timedelta(minutes=3)
    status(session, node, True, NOW - timedelta(minutes=2))
    TelemetryService(session).reject_reading(
        RejectedReadingCreate(
            mqtt_farm_id="finca-uts",
            mqtt_node_id="nodo-01",
            received_at=NOW - timedelta(minutes=1),
            reason="out_of_range",
            field="readings.air_temperature_c",
        )
    )
    rejected = service.check("finca-uts", "nodo-01", since, NOW)
    assert rejected.status == "problem"
    assert "fuera de rango (readings.air_temperature_c)" in rejected.steps[1].detail

    reading(session, node, NOW - timedelta(seconds=30), rssi_dbm=-85, air_temperature_c=None)
    weak = service.check("finca-uts", "nodo-01", since, NOW)
    assert steps(weak) == {
        "server": "ok",
        "reading": "ok",
        "sensors": "problem",
        "signal": "problem",
    }
    assert "Temperatura y humedad" in weak.steps[2].detail
    assert "-85 dBm" in weak.steps[3].detail


def test_without_since_only_the_last_minutes_count(session, node):
    service = NodeConnectionService(session, BROKER)
    status(session, node, True, NOW - timedelta(minutes=20))
    reading(session, node, NOW - timedelta(minutes=20))
    assert service.check("finca-uts", "nodo-01", None, NOW).status == "waiting"
    reading(session, node, NOW - timedelta(minutes=1), rssi_dbm=-72)
    regular = service.check("finca-uts", "nodo-01", None, NOW)
    assert regular.status == "ok" and "Regular" in regular.steps[3].detail
