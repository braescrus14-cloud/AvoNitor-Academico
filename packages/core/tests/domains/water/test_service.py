from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.models import IrrigationCommand
from avonitor_core.domains.water.models import Pump
from avonitor_core.domains.water.schemas import PumpCreate, PumpUpdate, WaterLevelCreate
from avonitor_core.domains.water.service import (
    DuplicatePumpError,
    InvalidPumpError,
    PumpNotFoundError,
    WaterService,
)

# 15:00 en Colombia.
NOW = datetime(2026, 11, 22, 20, 0, tzinfo=UTC)


@pytest.fixture
def nodes(session):
    """`nodo-01` y `nodo-02` en finca-uts y `nodo-09` en finca-dos."""
    farms, devices, created = FarmService(session), DeviceService(session), {}
    for farm_id, node_ids in (("finca-uts", ["nodo-01", "nodo-02"]), ("finca-dos", ["nodo-09"])):
        farm = farms.create_farm(
            FarmCreate(
                mqtt_farm_id=farm_id,
                name=farm_id,
                municipality="Bucaramanga, Santander",
                latitude=Decimal("7.1"),
                longitude=Decimal("-73.1"),
            )
        )
        plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
        for node_id in node_ids:
            created[node_id] = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
    return created


@pytest.fixture
def admin(session, monkeypatch):
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    data = AdminCreate(name="Ana", email="ana@example.test", password="una frase larga")
    return AuthService(session).create_admin(data)


def irrigated(session, node, hours_ago, liters):
    """Un riego cerrado del nodo, emitido hace `hours_ago` horas, con sus litros."""
    issued_at = NOW - timedelta(hours=hours_ago)
    session.add(
        IrrigationCommand(
            node_id=node.id,
            action="start",
            duration_s=300,
            origin="schedule",
            issued_at=issued_at,
            finished_at=issued_at + timedelta(minutes=5),
            end_reason="completed",
            water_volume_l=liters,
            water_volume_source="estimated",
        )
    )
    session.commit()


def well(session, nodes, **fields):
    """Un pozo de 10 000 L en finca-uts que riega `nodo-01`, dado de alta hace 10 días."""
    data = {
        "name": "Pozo",
        "source_kind": "well",
        "source_capacity_l": 10_000,
        "node_ids": [nodes["nodo-01"].id],
        **fields,
    }
    pump = WaterService(session).create_pump(nodes["nodo-01"].farm_id, PumpCreate(**data), NOW)
    session.get(Pump, pump.id).created_at = NOW - timedelta(days=10)
    session.commit()
    return pump


def test_a_pump_counts_the_liters_of_its_nodes_today_and_since_it_was_registered(session, nodes):
    pump = well(session, nodes)
    irrigated(session, nodes["nodo-01"], 2, 30)
    irrigated(session, nodes["nodo-01"], 48, 50)
    # Otro nodo de la finca, sin esta bomba: no cuenta.
    irrigated(session, nodes["nodo-02"], 1, 999)
    read = WaterService(session).get_pump(pump.id, NOW)
    assert (read.water_today_l, read.water_total_l, read.level) == (30, 80, None)


def test_the_available_water_discounts_what_was_irrigated_after_the_measurement(
    session, nodes, admin
):
    pump = well(session, nodes)
    irrigated(session, nodes["nodo-01"], 30, 400)
    service = WaterService(session)
    measured = WaterLevelCreate(level_l=8000, measured_at=NOW - timedelta(hours=24))
    service.record_level(pump.id, measured, admin.id, NOW)
    irrigated(session, nodes["nodo-01"], 3, 600)
    level = service.get_pump(pump.id, NOW).level
    assert (level.measured_l, level.used_since_l, level.available_l, level.available_pct) == (
        8000,
        600,
        7400,
        74.0,
    )


def test_a_measurement_above_the_capacity_or_in_the_future_is_rejected(session, nodes, admin):
    pump = well(session, nodes)
    service = WaterService(session)
    with pytest.raises(InvalidPumpError, match="pasa la capacidad"):
        service.record_level(
            pump.id, WaterLevelCreate(level_l=12_000, measured_at=NOW), admin.id, NOW
        )
    later = WaterLevelCreate(level_l=100, measured_at=NOW + timedelta(hours=1))
    with pytest.raises(InvalidPumpError, match="aún no llega"):
        service.record_level(pump.id, later, admin.id, NOW)


def test_the_network_has_no_capacity_nor_level(session, nodes, admin):
    with pytest.raises(ValidationError):
        PumpCreate(name="Acueducto", source_kind="network", source_capacity_l=100)
    pump = well(session, nodes, name="Acueducto", source_kind="network", source_capacity_l=None)
    service = WaterService(session)
    with pytest.raises(InvalidPumpError):
        service.record_level(pump.id, WaterLevelCreate(level_l=1, measured_at=NOW), admin.id, NOW)
    with pytest.raises(InvalidPumpError):
        service.update_pump(pump.id, PumpUpdate(source_capacity_l=500), NOW)


def test_a_node_moves_to_its_new_pump_and_a_node_of_another_farm_is_rejected(session, nodes):
    first = well(session, nodes)
    service = WaterService(session)
    farm_id = nodes["nodo-01"].farm_id
    second = service.create_pump(
        farm_id,
        PumpCreate(name="Tanque", source_kind="tank", node_ids=[nodes["nodo-01"].id]),
        NOW,
    )
    assert service.get_pump(first.id, NOW).node_ids == []
    assert second.node_ids == [nodes["nodo-01"].id]
    with pytest.raises(InvalidPumpError, match="no es de la finca"):
        service.update_pump(second.id, PumpUpdate(node_ids=[nodes["nodo-09"].id]), NOW)
    with pytest.raises(DuplicatePumpError):
        service.update_pump(second.id, PumpUpdate(name="Pozo"), NOW)


def test_the_history_has_one_value_per_farm_day_including_today(session, nodes):
    pump = well(session, nodes)
    irrigated(session, nodes["nodo-01"], 2, 30)
    irrigated(session, nodes["nodo-01"], 26, 20)
    irrigated(session, nodes["nodo-01"], 24 * 9, 500)
    history = WaterService(session).water_history(pump.id, 3, NOW)
    assert [(str(day.day), day.water_l) for day in history.days] == [
        ("2026-11-20", 0.0),
        ("2026-11-21", 20.0),
        ("2026-11-22", 30.0),
    ]
    assert history.total_l == 50


def test_a_missing_pump_or_a_long_history_is_an_error(session, nodes):
    pump = well(session, nodes)
    service = WaterService(session)
    with pytest.raises(PumpNotFoundError):
        service.get_pump(nodes["nodo-01"].id, NOW)
    with pytest.raises(InvalidPumpError):
        service.water_history(pump.id, 90, NOW)


def test_a_repeated_node_is_saved_once(session, nodes):
    # `pump_nodes.node_id` es la llave: repetido en la petición respondía 500 en PostgreSQL.
    first, second = nodes["nodo-01"], nodes["nodo-02"]
    service = WaterService(session)
    data = PumpCreate(name="Repetida", source_kind="network", node_ids=[first.id, first.id])
    pump = service.create_pump(first.farm_id, data, NOW)
    assert pump.node_ids == [first.id]
    changed = service.update_pump(pump.id, PumpUpdate(node_ids=[second.id, second.id]), NOW)
    assert changed.node_ids == [second.id]
