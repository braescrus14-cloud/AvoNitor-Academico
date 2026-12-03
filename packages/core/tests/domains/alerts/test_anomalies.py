"""Alertas del detector `quality` y la respuesta «¿Fue correcta?» (ADR 0013)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.alerts.anomalies import FRESH_FOR_S, anomaly_alert
from avonitor_core.domains.alerts.models import Alert
from avonitor_core.domains.alerts.rules import OFFLINE_GRACE
from avonitor_core.domains.alerts.service import (
    AlertNotFoundError,
    AlertService,
    NotAnAnomalyError,
)
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import (
    QualityFindingRead,
    ReadingQualityRead,
    RecommendationCreate,
)
from avonitor_core.domains.irrigation.service import IrrigationService

NOW = datetime(2026, 11, 23, 14, 0, tzinfo=UTC)
STUCK = QualityFindingRead(
    check="soil_stuck", severity="warning", evidence={"hours": 8.0, "soil_moisture_pct": 43.2}
)
JUMP = QualityFindingRead(
    check="soil_jump", severity="info", evidence={"from_pct": 40.0, "to_pct": 72.5}
)


@pytest.fixture
def farms(session):
    """Dos fincas con un nodo cada una: `nodo-01` en finca-uts y `nodo-09` en finca-dos."""
    service, devices, created = FarmService(session), DeviceService(session), {}
    for mqtt_farm_id, mqtt_node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
        farm = service.create_farm(
            FarmCreate(
                mqtt_farm_id=mqtt_farm_id,
                name=mqtt_farm_id,
                municipality="Bucaramanga, Santander",
                latitude=Decimal("7.1"),
                longitude=Decimal("-73.1"),
            )
        )
        plot = service.add_plot(mqtt_farm_id, PlotCreate(name="Lote"))
        node = devices.register_node(
            NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=mqtt_node_id, name="Nodo 1")
        )
        devices.update_status(node.id, NodeStatusUpdate(online=True, received_at=NOW))
        created[mqtt_farm_id] = (farm, node)
    return created


def checked(session, node, at, *findings):
    """Guarda una recomendación del nodo con la revisión de calidad `findings` en `at`."""
    data = RecommendationCreate(
        node_id=node.id,
        model_id=None,
        irrigation_recommended=False,
        inputs={},
        trigger="automatic",
        reason="Sin modelo en la prueba.",
        quality=ReadingQualityRead(model_version="quality-0.1.0", findings=list(findings)),
    )
    IrrigationService(session).record_recommendation(data, at)


def anomalies(alerts):
    return [alert for alert in alerts if alert.kind == "anomaly"]


def test_each_finding_of_a_fresh_check_raises_one_alert_with_its_reason(session, farms):
    farm, node = farms["finca-uts"]
    checked(session, node, NOW, STUCK, JUMP)
    created = anomalies(AlertService(session).raise_due(NOW + timedelta(minutes=1)))
    by_check = {alert.check_key: alert for alert in created}
    assert set(by_check) == {"soil_stuck", "soil_jump"}
    stuck = by_check["soil_stuck"]
    assert (stuck.farm_id, stuck.node_id, stuck.severity) == (farm.id, node.id, "warning")
    assert stuck.title == "La sonda del suelo parece trabada en Nodo 1"
    assert "43,2 % sin moverse desde hace 8 horas" in stuck.description
    # El texto es para la finca: la versión del detector va aparte, no en la descripción.
    assert "quality" not in stuck.description and "modelo" not in stuck.description
    assert stuck.model_version == "quality-0.1.0" and stuck.evidence == STUCK.evidence
    assert stuck.feedback is None
    assert "de 40,0 % a 72,5 %" in by_check["soil_jump"].description
    # La revisión cada pocos segundos no la repite.
    assert anomalies(AlertService(session).raise_due(NOW + timedelta(minutes=2))) == []


def test_resolving_while_the_fault_persists_does_not_raise_it_again(session, farms):
    _, node = farms["finca-uts"]
    service = AlertService(session)
    checked(session, node, NOW, STUCK)
    [alert] = anomalies(service.raise_due(NOW))
    service.update_status(alert.id, [farms["finca-uts"][0]], "resolved", NOW)
    checked(session, node, NOW + timedelta(minutes=30), STUCK)
    assert anomalies(service.raise_due(NOW + timedelta(minutes=31))) == []
    # Una revisión sin la falla cierra el episodio: si vuelve, es una alerta nueva.
    checked(session, node, NOW + timedelta(hours=1))
    checked(session, node, NOW + timedelta(hours=2), STUCK)
    again = anomalies(service.raise_due(NOW + timedelta(hours=2, minutes=1)))
    assert [item.check_key for item in again] == ["soil_stuck"]


def test_an_old_check_or_a_recommendation_without_check_raises_nothing(session, farms):
    _, node = farms["finca-uts"]
    checked(session, node, NOW, STUCK)
    later = NOW + timedelta(seconds=FRESH_FOR_S + 60)
    assert anomalies(AlertService(session).raise_due(later)) == []
    data = RecommendationCreate(
        node_id=node.id,
        model_id=None,
        irrigation_recommended=False,
        inputs={},
        trigger="automatic",
        reason="Sin inferencia.",
    )
    IrrigationService(session).record_recommendation(data, later)
    assert anomalies(AlertService(session).raise_due(later)) == []


def test_an_anomaly_alert_needs_its_node_check_and_model(session, farms):
    farm, node = farms["finca-uts"]
    alert = anomaly_alert(node, STUCK, "quality-0.1.0")
    row = Alert(**alert.model_dump(exclude={"model_version"}), created_at=NOW, updated_at=NOW)
    session.add(row)
    with pytest.raises(IntegrityError):
        session.flush()


@pytest.fixture
def reviewer(session):
    data = AdminCreate(name="Ana", email="ana@finca.co", password=SecretStr("clave-de-prueba-1"))
    return AuthService(session).create_admin(data)


def test_the_answer_is_kept_with_who_and_when_and_can_change(session, farms, reviewer):
    farm, node = farms["finca-uts"]
    service = AlertService(session)
    checked(session, node, NOW, STUCK)
    [alert] = anomalies(service.raise_due(NOW))
    answered = service.answer_feedback(alert.id, [farm], False, reviewer.id, NOW)
    assert (answered.feedback, answered.feedback_at) == (False, NOW)
    again = service.answer_feedback(alert.id, [farm], True, reviewer.id, NOW + timedelta(hours=1))
    assert (again.feedback, again.feedback_at) == (True, NOW + timedelta(hours=1))
    assert session.get(Alert, alert.id).feedback_by == reviewer.id


def test_only_detector_alerts_of_your_farms_take_an_answer(session, farms, reviewer):
    farm, node = farms["finca-uts"]
    other_farm, _ = farms["finca-dos"]
    service = AlertService(session)
    checked(session, node, NOW, STUCK)
    [alert] = anomalies(service.raise_due(NOW))
    with pytest.raises(AlertNotFoundError):
        service.answer_feedback(alert.id, [other_farm], True, reviewer.id, NOW)
    DeviceService(session).update_status(node.id, NodeStatusUpdate(online=False, received_at=NOW))
    offline = [a for a in service.raise_due(NOW + OFFLINE_GRACE) if a.kind != "anomaly"]
    with pytest.raises(NotAnAnomalyError):
        service.answer_feedback(offline[0].id, [farm], True, reviewer.id, NOW)
