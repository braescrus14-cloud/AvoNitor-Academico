import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.devices.kit import InvalidKitError
from avonitor_core.domains.devices.models import Node, Sensor
from avonitor_core.domains.devices.schemas import (
    KitUpdate,
    NodeCreate,
    NodeStatusUpdate,
    NodeUpdate,
)
from avonitor_core.domains.devices.service import (
    STALE_READING_AFTER,
    AmbiguousNodeError,
    DeviceService,
    InvalidNodeError,
    NodeNotFoundError,
)
from avonitor_core.domains.farms.schemas import CropCreate, FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

RECEIVED_AT = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


def make_farm(session, public_id: str):
    farms = FarmService(session)
    farm = farms.create_farm(
        FarmCreate(
            mqtt_farm_id=public_id,
            name=public_id,
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1"),
            longitude=Decimal("-73.1"),
        )
    )
    return farm, farms.add_plot(public_id, PlotCreate(name="Lote 1"))


@pytest.fixture
def uts(session):
    return make_farm(session, "finca-uts")


def register(session, farm, plot, mqtt_node_id="nodo-01"):
    data = NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=mqtt_node_id, name="Nodo")
    return DeviceService(session).register_node(data)


def test_register_and_resolve_node_by_topic_ids(session, uts):
    node = register(session, *uts)
    assert DeviceService(session).resolve_node("finca-uts", "nodo-01") == node
    assert [n.mqtt_node_id for n in DeviceService(session).list_nodes("finca-uts")] == ["nodo-01"]


@pytest.mark.parametrize(("farm_id", "node_id"), [("finca-x", "nodo-01"), ("finca-uts", "nodo-99")])
def test_unknown_farm_or_node_is_not_resolved(session, uts, farm_id, node_id):
    register(session, *uts)
    with pytest.raises(NodeNotFoundError, match=f"{farm_id}/{node_id}"):
        DeviceService(session).resolve_node(farm_id, node_id)


def test_same_public_node_id_is_allowed_in_another_farm(session, uts):
    register(session, *uts)
    other_farm, other_plot = make_farm(session, "finca-dos")
    assert register(session, other_farm, other_plot).farm_id == other_farm.id
    with pytest.raises(InvalidNodeError, match="nodo-01"):
        register(session, *uts)


def test_node_cannot_go_in_a_plot_of_another_farm(session, uts):
    farm, _ = uts
    _, other_plot = make_farm(session, "finca-dos")
    with pytest.raises(InvalidNodeError, match="no es de la finca"):
        register(session, farm, other_plot)


def test_database_also_blocks_a_plot_of_another_farm(session, uts):
    # Salvaguarda si alguien escribe sin pasar por el servicio: la FK compuesta lo impide.
    farm, _ = uts
    _, other_plot = make_farm(session, "finca-dos")
    session.add(Node(farm_id=farm.id, plot_id=other_plot.id, mqtt_node_id="nodo-01", name="N"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_update_node_changes_only_what_comes(session, uts):
    farm, plot = uts
    node = register(session, farm, plot)
    other = FarmService(session).add_plot("finca-uts", PlotCreate(name="Lote sur"))
    updated = DeviceService(session).update_node(
        node.id, NodeUpdate(plot_id=other.id, latitude=Decimal("7.08"), longitude=Decimal("-73.05"))
    )
    assert (updated.name, updated.plot_id, updated.mqtt_node_id) == ("Nodo", other.id, "nodo-01")
    assert updated.latitude == Decimal("7.08")


def test_update_node_refuses_a_plot_of_another_farm_and_an_unknown_node(session, uts):
    node = register(session, *uts)
    _, other_plot = make_farm(session, "finca-dos")
    with pytest.raises(InvalidNodeError, match="no es de la finca"):
        DeviceService(session).update_node(node.id, NodeUpdate(plot_id=other_plot.id))
    assert DeviceService(session).get_node(node.id).plot_id == node.plot_id
    with pytest.raises(NodeNotFoundError):
        DeviceService(session).update_node(uuid.uuid4(), NodeUpdate(name="X"))


def test_update_node_keeps_the_topic_id_and_coordinates_together():
    with pytest.raises(ValidationError):
        NodeUpdate(mqtt_node_id="nodo-99")
    with pytest.raises(ValidationError, match="juntas"):
        NodeUpdate(latitude=Decimal("7.1"))


def test_node_coordinates_go_together(uts):
    farm, plot = uts
    with pytest.raises(ValidationError, match="juntas"):
        NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id="nodo-01", name="N", latitude=7.1)


def test_last_will_keeps_the_previous_status_fields(session, uts):
    node = register(session, *uts)
    service = DeviceService(session)
    service.update_status(
        node.id,
        NodeStatusUpdate(
            online=True,
            firmware_version="1.5.0",
            uptime_s=120,
            valve_open=False,
            received_at=RECEIVED_AT,
        ),
    )
    last_will = service.update_status(
        node.id, NodeStatusUpdate(online=False, received_at=RECEIVED_AT)
    )
    assert last_will.online is False
    assert last_will.firmware_version == "1.5.0"
    assert last_will.valve_open is False


def test_status_of_an_unknown_node_is_rejected(session):
    with pytest.raises(NodeNotFoundError):
        DeviceService(session).update_status(
            uuid.UUID(int=0), NodeStatusUpdate(online=True, received_at=RECEIVED_AT)
        )


@pytest.mark.parametrize(
    "values",
    [{"uptime_s": 2**63}, {"firmware_version": "1" * 51}, {"firmware_version": "1.5\x00"}],
)
def test_status_that_does_not_fit_its_columns_is_refused(values):
    with pytest.raises(ValidationError):
        NodeStatusUpdate(online=True, received_at=RECEIVED_AT, **values)


def record(session, node, observed_at, **values):
    TelemetryService(session).record_reading(
        TelemetryReadingCreate(
            node_id=node.id,
            observed_at=observed_at,
            received_at=observed_at + timedelta(seconds=2),
            seq=1,
            schema_version="telemetry.v2",
            **values,
        )
    )


def test_overview_of_a_node_that_never_reported(session, uts):
    farm, plot = uts
    register(session, farm, plot)
    [overview] = DeviceService(session).node_overviews([farm], RECEIVED_AT)
    assert (overview.node_id, overview.farm_id, overview.lot) == ("nodo-01", "finca-uts", "Lote 1")
    assert overview.online is False
    assert overview.last_seen_at is None and overview.latest_reading is None


def test_overview_joins_status_and_latest_reading(session, uts):
    farm, plot = uts
    node = register(session, farm, plot)
    service = DeviceService(session)
    service.update_status(
        node.id,
        NodeStatusUpdate(
            online=True, firmware_version="1.5.0", valve_open=False, received_at=RECEIVED_AT
        ),
    )
    record(session, node, RECEIVED_AT, soil_moisture_pct=Decimal("40.0"))
    record(
        session,
        node,
        RECEIVED_AT + timedelta(minutes=1),
        soil_moisture_pct=Decimal("38.5"),
        light_detected=True,
        rssi_dbm=-67,
        sensors={"soil_moisture_1_pct": 37.9},
    )
    [overview] = service.node_overviews([farm], RECEIVED_AT + timedelta(minutes=2))
    assert overview.online is True and overview.firmware_version == "1.5.0"
    assert overview.valve_open is False and overview.rssi_dbm == -67
    latest = overview.latest_reading
    assert latest.ts == RECEIVED_AT + timedelta(minutes=1) and latest.stale is False
    assert latest.soil_moisture_pct == 38.5 and latest.air_temperature_c is None
    assert latest.sensors == {"soil_moisture_1_pct": 37.9}
    assert overview.last_seen_at == RECEIVED_AT + timedelta(minutes=1, seconds=2)


def test_reading_older_than_the_threshold_is_stale(session, uts):
    farm, plot = uts
    record(session, register(session, farm, plot), RECEIVED_AT)
    service = DeviceService(session)
    [fresh] = service.node_overviews([farm], RECEIVED_AT + STALE_READING_AFTER)
    [old] = service.node_overviews([farm], RECEIVED_AT + STALE_READING_AFTER + timedelta(seconds=1))
    assert fresh.latest_reading.stale is False
    assert old.latest_reading.stale is True


def test_last_will_does_not_count_as_seen(session, uts):
    farm, plot = uts
    node = register(session, farm, plot)
    service = DeviceService(session)
    record(session, node, RECEIVED_AT)
    later = RECEIVED_AT + timedelta(minutes=30)
    service.update_status(node.id, NodeStatusUpdate(online=False, received_at=later))
    [overview] = service.node_overviews([farm], later)
    assert overview.online is False
    assert overview.last_seen_at == RECEIVED_AT + timedelta(seconds=2)


def test_overview_lists_only_active_nodes_of_the_given_farms(session, uts):
    farm, plot = uts
    other_farm, other_plot = make_farm(session, "finca-dos")
    register(session, farm, plot, "nodo-01")
    retired = register(session, farm, plot, "nodo-02")
    register(session, other_farm, other_plot, "nodo-01")
    session.get(Node, retired.id).is_active = False
    session.commit()
    overviews = DeviceService(session).node_overviews([farm], RECEIVED_AT)
    assert [(o.farm_id, o.node_id) for o in overviews] == [("finca-uts", "nodo-01")]


def test_find_node_looks_only_in_the_given_farms(session, uts):
    farm, plot = uts
    other_farm, other_plot = make_farm(session, "finca-dos")
    register(session, farm, plot, "nodo-01")
    register(session, other_farm, other_plot, "nodo-09")
    service = DeviceService(session)
    assert service.find_node([farm], "nodo-01").mqtt_node_id == "nodo-01"
    with pytest.raises(NodeNotFoundError):
        service.find_node([farm], "nodo-09")


def test_same_node_id_in_two_visible_farms_is_ambiguous(session, uts):
    farm, plot = uts
    other_farm, other_plot = make_farm(session, "finca-dos")
    register(session, farm, plot, "nodo-01")
    register(session, other_farm, other_plot, "nodo-01")
    service = DeviceService(session)
    with pytest.raises(AmbiguousNodeError):
        service.find_node([farm, other_farm], "nodo-01")
    assert service.find_node([other_farm], "nodo-01").farm_id == other_farm.id


def test_active_nodes_of_every_farm_and_the_variety_of_their_plot(session, uts):
    farm, plot = uts
    other_farm, other_plot = make_farm(session, "finca-dos")
    first = register(session, farm, plot)
    retired = register(session, farm, plot, "nodo-02")
    session.get(Node, retired.id).is_active = False
    session.commit()
    other = register(session, other_farm, other_plot)
    FarmService(session).add_crop(plot.id, CropCreate(variety="Hass"))
    devices = DeviceService(session)
    assert {n.id for n in devices.active_nodes()} == {first.id, other.id}
    assert devices.get_node(first.id) == first
    assert (devices.node_variety(first.id), devices.node_variety(other.id)) == ("Hass", None)
    with pytest.raises(NodeNotFoundError):
        devices.get_node(uuid.uuid4())


def test_nodes_of_the_given_farms_and_only_the_online_ones(session, uts):
    farm, plot = uts
    online = register(session, farm, plot)
    offline = register(session, farm, plot, "nodo-02")
    register(session, farm, plot, "nodo-03")
    devices = DeviceService(session)
    devices.update_status(online.id, NodeStatusUpdate(online=True, received_at=RECEIVED_AT))
    devices.update_status(offline.id, NodeStatusUpdate(online=False, received_at=RECEIVED_AT))
    farm_read = FarmService(session).get_farm("finca-uts")
    assert len(devices.nodes_of([farm_read])) == 3
    assert devices.nodes_of([farm_read], online_only=True) == [online]
    assert devices.nodes_of([]) == []


def test_node_health_counts_the_last_hour_and_checks_each_sensor(session, uts):
    node = register(session, *uts)
    service = DeviceService(session)
    service.update_status(node.id, NodeStatusUpdate(online=True, received_at=RECEIVED_AT))
    telemetry = TelemetryService(session)
    # Una lectura vieja (fuera de la hora) y dos recientes con un `seq` perdido entre ellas.
    for minutes_ago, seq in [(90, 1), (3, 10), (1, 12)]:
        moment = RECEIVED_AT - timedelta(minutes=minutes_ago)
        telemetry.record_reading(
            TelemetryReadingCreate(
                node_id=node.id,
                observed_at=moment,
                received_at=moment,
                seq=seq,
                schema_version="telemetry.v2",
                soil_moisture_pct=Decimal("38.5"),
                light_detected=True,
                rssi_dbm=-70,
            )
        )
    [health] = service.node_health([uts[0]], RECEIVED_AT)
    assert (health.node_id, health.online, health.readings_last_hour) == ("nodo-01", True, 2)
    assert (health.expected_readings_per_hour, health.packet_loss_pct) == (60, 33.33)
    assert health.rssi_dbm == -70
    status = {sensor.key: (sensor.status, sensor.value) for sensor in health.sensors}
    # El DHT22 no mandó temperatura: el nodo responde, el sensor no.
    assert status == {"soil": ("ok", 38.5), "dht22": ("no_data", None), "ldr": ("ok", None)}
    assert [(a.key, a.status) for a in health.actuators] == [("relay", "ok")]


def test_node_health_of_an_offline_or_silent_node(session, uts):
    farm, plot = uts
    offline, silent = register(session, farm, plot), register(session, farm, plot, "nodo-02")
    service = DeviceService(session)
    service.update_status(offline.id, NodeStatusUpdate(online=False, received_at=RECEIVED_AT))
    service.update_status(silent.id, NodeStatusUpdate(online=True, received_at=RECEIVED_AT))
    gone, quiet = service.node_health([farm], RECEIVED_AT)
    assert {s.status for s in gone.sensors} == {"offline"}
    assert [a.status for a in gone.actuators] == ["offline"]
    assert {s.status for s in quiet.sensors} == {"no_data"}
    assert (quiet.readings_last_hour, quiet.packet_loss_pct) == (0, None)


def test_node_without_kit_uses_the_factory_kit(session, uts):
    node = register(session, *uts)
    node_kit = DeviceService(session).node_kit(node.id)
    assert node_kit.defined is False
    assert [(item.model, item.count) for item in node_kit.items] == [
        ("YL-100", 1),
        ("DHT22", 1),
        ("LDR", 1),
    ]
    assert [sensor.key for sensor in node_kit.sensors] == ["soil", "air", "light"]


def test_set_kit_replaces_sensors_and_deactivates_the_ones_that_leave(session, uts):
    node = register(session, *uts)
    devices = DeviceService(session)
    devices.set_kit(
        node.id, KitUpdate(items=[{"model": "YL-100", "count": 1}, {"model": "LDR", "count": 1}])
    )
    node_kit = devices.set_kit(
        node.id, KitUpdate(items=[{"model": "YL-100", "count": 2}, {"model": "DHT22", "count": 1}])
    )
    assert node_kit.defined is True
    assert [sensor.key for sensor in node_kit.sensors] == ["soil_1", "soil_2", "air"]
    stored = {s.sensor_key: s.is_active for s in session.scalars(select(Sensor))}
    # «soil» y «light» salen del kit pero quedan guardados, inactivos.
    assert stored == {"soil": False, "light": False, "soil_1": True, "soil_2": True, "air": True}


def test_set_kit_rejects_an_invalid_kit_without_changing_anything(session, uts):
    node = register(session, *uts)
    devices = DeviceService(session)
    with pytest.raises(InvalidKitError):
        devices.set_kit(node.id, KitUpdate(items=[{"model": "DHT22", "count": 3}]))
    assert devices.node_kit(node.id).defined is False


def test_kit_update_repeats_no_model():
    with pytest.raises(ValidationError, match="una sola vez"):
        KitUpdate(items=[{"model": "LDR", "count": 1}, {"model": "LDR", "count": 1}])
