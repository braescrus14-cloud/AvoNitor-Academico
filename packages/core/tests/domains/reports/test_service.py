import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate, UserCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import RecommendationCreate
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.reports.schemas import ReportCreate
from avonitor_core.domains.reports.service import ReportNotFoundError, ReportService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

START = datetime(2026, 11, 10, tzinfo=UTC)
END = START + timedelta(days=7)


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
def author(session, nodes, monkeypatch):
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    auth = AuthService(session)
    auth.create_admin(AdminCreate(name="Ana", email="ana@finca.co", password="una frase larga"))
    data = UserCreate(
        name="Luis",
        email="luis@finca.co",
        role="farmer",
        password="temporal-123",
        farm_ids=["finca-uts"],
    )
    return auth.create_user(data)


def request(author, *nodes, **fields) -> ReportCreate:
    values = {
        "title": "Semana 46",
        "from_at": START,
        "to_at": END,
        "node_ids": [node.id for node in nodes],
        "created_by": author.id,
    }
    return ReportCreate(**{**values, **fields})


def moisture(session, node, at: datetime, value: str) -> None:
    TelemetryService(session).record_reading(
        TelemetryReadingCreate(
            node_id=node.id,
            observed_at=at,
            received_at=at,
            schema_version="telemetry.v2",
            soil_moisture_pct=Decimal(value),
        )
    )


def test_a_report_keeps_the_summary_of_its_period(session, nodes, author):
    one, two = nodes["nodo-01"], nodes["nodo-02"]
    moisture(session, one, START + timedelta(days=1), "40.0")
    moisture(session, one, START + timedelta(days=2), "30.0")
    moisture(session, one, END + timedelta(days=1), "10.0")
    analysis = RecommendationCreate(
        node_id=one.id,
        model_id=None,
        irrigation_recommended=False,
        probability=None,
        inputs={},
        trigger="automatic",
        reason="Sin modelo",
    )
    IrrigationService(session).record_recommendation(analysis, START + timedelta(hours=3))
    report = ReportService(session).create_report(request(author, two, one, one))
    assert report.status == "ready" and report.node_ids == [two.id, one.id]
    summary = report.summary
    assert [n.node_id for n in summary.nodes] == [two.id, one.id]
    soil = summary.nodes[1].variables["soil_moisture_pct"]
    assert (soil.avg, soil.min, soil.max) == (35.0, 30.0, 40.0)
    assert summary.nodes[0].variables["light_detected"].avg is None
    assert (summary.analysis.runs, summary.irrigation.count, summary.alerts) == (1, 0, 0)
    # Es una foto: una lectura que llega después no cambia el reporte guardado.
    moisture(session, one, START + timedelta(days=3), "20.0")
    again = ReportService(session).get_report(report.id, [one.id, two.id])
    assert again.summary == summary


def test_only_reports_whose_nodes_are_all_visible_are_listed(session, nodes, author):
    service = ReportService(session)
    own = service.create_report(request(author, nodes["nodo-01"]))
    mixed = service.create_report(request(author, nodes["nodo-01"], nodes["nodo-09"]))
    uts = [nodes["nodo-01"].id, nodes["nodo-02"].id]
    assert [r.id for r in service.reports_for(uts)] == [own.id]
    everything = uts + [nodes["nodo-09"].id]
    assert {r.id for r in service.reports_for(everything)} == {own.id, mixed.id}
    with pytest.raises(ReportNotFoundError):
        service.get_report(mixed.id, uts)
    with pytest.raises(ReportNotFoundError):
        service.get_report(uuid.uuid4(), everything)


@pytest.mark.parametrize(
    "fields",
    [
        {"to_at": START},
        {"to_at": START - timedelta(hours=1)},
        {"to_at": START + timedelta(days=90, seconds=1)},
        {"node_ids": []},
        {"title": "   "},
        {"title": "x" * 151},
    ],
)
def test_a_report_needs_a_valid_period_nodes_and_title(nodes, author, fields):
    with pytest.raises(ValidationError):
        request(author, nodes["nodo-01"], **fields)


def test_a_naive_period_is_taken_as_utc(nodes, author):
    naive = request(author, nodes["nodo-01"], from_at=START.replace(tzinfo=None))
    assert naive.from_at == START


def test_the_author_of_a_report_is_disabled_instead_of_deleted(session, nodes, author):
    ReportService(session).create_report(request(author, nodes["nodo-01"]))
    assert AuthService(session).remove_user(author.id) == "disabled"
