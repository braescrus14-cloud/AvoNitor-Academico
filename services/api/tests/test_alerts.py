from datetime import UTC, datetime, timedelta

import pytest

from avonitor_api.config import settings
from avonitor_core.domains.alerts.rules import OFFLINE_GRACE
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation.schemas import (
    QualityFindingRead,
    ReadingQualityRead,
    RecommendationCreate,
)
from avonitor_core.domains.irrigation.service import IrrigationService

ALERTS = "/api/v1/alerts"
T0 = datetime(2026, 11, 21, 14, 0, tzinfo=UTC)


@pytest.fixture
def alerts(db, world):
    """Un nodo desconectado en cada finca: `nodo-01` (finca-uts) y `nodo-09` (finca-dos)."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
            node = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
            devices.update_status(node.id, NodeStatusUpdate(online=False, received_at=T0))
        AlertService(session).raise_due(T0 + OFFLINE_GRACE)


def test_alerts_need_a_session(client, alerts):
    assert client.get(ALERTS).status_code == 401


def test_farmer_sees_only_the_alerts_of_own_farm(client, alerts, login):
    response = client.get(ALERTS, headers=login("luis@finca.co"))
    assert response.status_code == 200
    [alert] = response.json()
    assert (alert["farm_id"], alert["node_id"], alert["kind"]) == (
        "finca-uts",
        "nodo-01",
        "node_offline",
    )
    assert (alert["severity"], alert["status"], alert["title"]) == (
        "critical",
        "new",
        "nodo-01 se desconectó",
    )
    hidden = client.get(ALERTS, params={"farm_id": "finca-dos"}, headers=login("luis@finca.co"))
    assert hidden.status_code == 404


def test_admin_sees_every_farm_and_can_filter(client, alerts, login):
    headers = login("ana@finca.co")
    assert {a["node_id"] for a in client.get(ALERTS, headers=headers).json()} == {
        "nodo-01",
        "nodo-09",
    }
    only_dos = client.get(ALERTS, params={"farm_id": "finca-dos"}, headers=headers).json()
    assert [a["node_id"] for a in only_dos] == ["nodo-09"]
    assert client.get(ALERTS, params={"status": "resolved"}, headers=headers).json() == []
    assert client.get(ALERTS, params={"status": "new,vista"}, headers=headers).status_code == 422


def test_farmer_marks_an_alert_seen_then_resolved(client, alerts, login):
    headers = login("luis@finca.co")
    [alert] = client.get(ALERTS, headers=headers).json()
    path = f"{ALERTS}/{alert['id']}"
    seen = client.patch(path, json={"status": "seen"}, headers=headers)
    assert (seen.status_code, seen.json()["status"]) == (200, "seen")
    resolved = client.patch(path, json={"status": "resolved"}, headers=headers).json()
    assert (resolved["status"], resolved["resolved_at"] is not None) == ("resolved", True)
    back = client.patch(path, json={"status": "seen"}, headers=headers)
    assert back.status_code == 409
    assert client.get(ALERTS, params={"status": "new,seen"}, headers=headers).json() == []


@pytest.mark.parametrize("body", [{"status": "new"}, {"status": "seen", "title": "x"}, {}])
def test_a_bad_change_is_refused(client, alerts, login, body):
    headers = login("luis@finca.co")
    [alert] = client.get(ALERTS, headers=headers).json()
    response = client.patch(f"{ALERTS}/{alert['id']}", json=body, headers=headers)
    assert response.status_code == 422


def test_an_alert_of_another_farm_is_not_revealed(client, alerts, login):
    other = client.get(ALERTS, params={"farm_id": "finca-dos"}, headers=login("ana@finca.co"))
    [alert] = other.json()
    headers = login("luis@finca.co")
    response = client.patch(f"{ALERTS}/{alert['id']}", json={"status": "seen"}, headers=headers)
    assert response.status_code == 404
    # Y la alerta ajena sigue nueva.
    still = client.get(ALERTS, params={"farm_id": "finca-dos"}, headers=login("ana@finca.co"))
    assert still.json()[0]["status"] == "new"


RULES = f"{ALERTS}/rules"


@pytest.fixture
def rules(db, world):
    """Las reglas por defecto en las dos fincas."""
    with db() as session:
        farms, alerts = FarmService(session), AlertService(session)
        for farm_id in ("finca-uts", "finca-dos"):
            alerts.add_default_rules(farms.get_farm(farm_id).id)


def dry_soil(client, headers, farm_id: str = "finca-uts") -> dict:
    listed = client.get(RULES, headers=headers, params={"farm_id": farm_id}).json()
    return next(rule for rule in listed if rule["name"] == "Suelo seco")


def test_farmer_lists_only_the_rules_of_own_farm(client, rules, login):
    # P-36: antes no había forma de ver las reglas sin entrar a la base.
    assert client.get(RULES).status_code == 401
    farmer = login("luis@finca.co")
    listed = client.get(RULES, headers=farmer).json()
    assert listed and {rule["farm_id"] for rule in listed} == {"finca-uts"}
    assert {rule["node_id"] for rule in listed} == {None}
    assert {rule["editable"] for rule in listed} == {False}
    params = {"farm_id": "finca-dos"}
    assert client.get(RULES, headers=farmer, params=params).status_code == 404


def test_admin_adjusts_a_rule(client, rules, login):
    admin = login("ana@finca.co")
    rule = dry_soil(client, admin)
    body = {"threshold_value": 30, "severity": "critical"}
    response = client.patch(f"{RULES}/{rule['id']}", headers=admin, json=body)
    assert response.status_code == 200
    changed = response.json()
    assert (changed["threshold_value"], changed["severity"], changed["operator"]) == (
        30,
        "critical",
        rule["operator"],
    )
    assert dry_soil(client, admin) == changed


def test_farmer_cannot_adjust_rules_unless_it_is_enabled(client, rules, login, monkeypatch):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    own, other = dry_soil(client, admin), dry_soil(client, admin, "finca-dos")
    body = {"is_active": False}
    assert client.patch(f"{RULES}/{own['id']}", headers=farmer, json=body).status_code == 403
    assert dry_soil(client, admin)["is_active"] is True
    assert dry_soil(client, admin)["editable"] is True
    monkeypatch.setattr(settings, "api_alert_rules_farmers_can_edit", True)
    assert dry_soil(client, farmer)["editable"] is True
    assert client.patch(f"{RULES}/{own['id']}", headers=farmer, json=body).status_code == 200
    # Ni con el permiso ve las reglas de una finca ajena: 404 sin revelar que existe.
    assert client.patch(f"{RULES}/{other['id']}", headers=farmer, json=body).status_code == 404
    assert dry_soil(client, admin, "finca-dos")["is_active"] is True


def test_a_technician_never_adjusts_rules(client, rules, technician, login, monkeypatch):
    # [PROVISIONAL] Ve todas las fincas, pero el permiso de los agricultores no lo incluye.
    admin, tecnico = login("ana@finca.co"), login("tec@finca.co")
    monkeypatch.setattr(settings, "api_alert_rules_farmers_can_edit", True)
    rule = dry_soil(client, tecnico, "finca-dos")
    assert rule["editable"] is False
    body = {"is_active": False}
    assert client.patch(f"{RULES}/{rule['id']}", headers=tecnico, json=body).status_code == 403
    assert dry_soil(client, admin, "finca-dos")["is_active"] is True


@pytest.mark.parametrize(
    ("body", "code"),
    [({"threshold_value": 120}, 400), ({}, 422), ({"operator": ">"}, 422)],
)
def test_a_bad_rule_change_is_refused(client, rules, login, body, code):
    admin = login("ana@finca.co")
    rule = dry_soil(client, admin)
    assert client.patch(f"{RULES}/{rule['id']}", headers=admin, json=body).status_code == code
    assert dry_soil(client, admin) == rule


def test_the_web_reports_the_alerts_it_showed(client, alerts, login):
    # P-10: la API guarda cuándo se mostró por primera vez, solo en las fincas que ve.
    farmer, admin = login("luis@finca.co"), login("ana@finca.co")
    every = {alert["farm_id"]: alert for alert in client.get(ALERTS, headers=admin).json()}
    ids = [every["finca-uts"]["id"], every["finca-dos"]["id"]]
    assert client.post(f"{ALERTS}/displayed", json={"alert_ids": ids}).status_code == 401
    response = client.post(f"{ALERTS}/displayed", headers=farmer, json={"alert_ids": ids})
    assert response.status_code == 204
    shown = {
        alert["farm_id"]: alert["displayed_at"]
        for alert in client.get(ALERTS, headers=admin).json()
    }
    assert shown["finca-uts"] is not None
    assert shown["finca-dos"] is None


@pytest.mark.parametrize("body", [{"alert_ids": []}, {"alert_ids": ["no-es-uuid"]}, {}])
def test_a_bad_displayed_notice_is_refused(client, alerts, login, body):
    response = client.post(f"{ALERTS}/displayed", headers=login("luis@finca.co"), json=body)
    assert response.status_code == 422


@pytest.fixture
def anomalies(db, alerts):
    """Además de la desconexión, una sonda pegada en cada nodo según el detector `quality`."""
    with db() as session:
        devices, irrigation = DeviceService(session), IrrigationService(session)
        for node in devices.active_nodes():
            quality = ReadingQualityRead(
                model_version="quality-0.1.0",
                findings=[
                    QualityFindingRead(
                        check="soil_stuck",
                        severity="warning",
                        evidence={"hours": 8.0, "soil_moisture_pct": 43.2},
                    )
                ],
            )
            data = RecommendationCreate(
                node_id=node.id,
                model_id=None,
                irrigation_recommended=False,
                inputs={},
                trigger="automatic",
                reason="Sin modelo en la prueba.",
                quality=quality,
            )
            irrigation.record_recommendation(data, T0)
        AlertService(session).raise_due(T0 + timedelta(seconds=6))


def detector_alert(client, headers, farm_id="finca-uts") -> dict:
    listed = client.get(ALERTS, params={"farm_id": farm_id}, headers=headers).json()
    return next(item for item in listed if item["kind"] == "anomaly")


def test_a_detector_alert_comes_with_its_check_model_and_numbers(client, anomalies, login):
    alert = detector_alert(client, login("luis@finca.co"))
    assert (alert["node_id"], alert["check_key"], alert["model_version"]) == (
        "nodo-01",
        "soil_stuck",
        "quality-0.1.0",
    )
    assert alert["evidence"] == {"hours": 8.0, "soil_moisture_pct": 43.2}
    assert (alert["feedback"], alert["feedback_at"]) == (None, None)


def test_the_farmer_answers_whether_the_detector_was_right(client, anomalies, login):
    headers = login("luis@finca.co")
    alert = detector_alert(client, headers)
    url = f"{ALERTS}/{alert['id']}/feedback"
    assert client.post(url, json={"correct": False}).status_code == 401
    answered = client.post(url, json={"correct": False}, headers=headers)
    assert answered.status_code == 200, answered.text
    assert answered.json()["feedback"] is False and answered.json()["feedback_at"]
    changed = client.post(url, json={"correct": True}, headers=headers).json()
    assert changed["feedback"] is True
    assert detector_alert(client, headers)["feedback"] is True


def test_an_alert_of_another_farm_or_not_from_the_detector_takes_no_answer(
    client, anomalies, login
):
    farmer, admin = login("luis@finca.co"), login("ana@finca.co")
    foreign = detector_alert(client, admin, "finca-dos")
    url = f"{ALERTS}/{foreign['id']}/feedback"
    assert client.post(url, json={"correct": True}, headers=farmer).status_code == 404
    assert detector_alert(client, admin, "finca-dos")["feedback"] is None
    listed = client.get(ALERTS, params={"farm_id": "finca-uts"}, headers=farmer).json()
    offline = next(item for item in listed if item["kind"] == "node_offline")
    response = client.post(
        f"{ALERTS}/{offline['id']}/feedback", json={"correct": True}, headers=farmer
    )
    assert response.status_code == 409
    bad = client.post(f"{ALERTS}/{offline['id']}/feedback", json={"correct": "sí"}, headers=farmer)
    assert bad.status_code == 422
