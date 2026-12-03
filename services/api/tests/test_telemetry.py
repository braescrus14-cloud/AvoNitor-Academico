from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

RECENT = "/api/v1/telemetry/recent"
HISTORY = "/api/v1/telemetry/history"
T0 = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)


@pytest.fixture
def readings(db, world):
    """`nodo-01` en las dos fincas (con tres lecturas en `finca-uts`) y `nodo-09` en `finca-dos`."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        nodes = {}
        for farm_id, node_id in (
            ("finca-uts", "nodo-01"),
            ("finca-dos", "nodo-01"),
            ("finca-dos", "nodo-09"),
        ):
            farm = farms.get_farm(farm_id)
            plots = farms.list_plots(farm_id) or [farms.add_plot(farm_id, PlotCreate(name="Lote"))]
            nodes[farm_id, node_id] = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plots[0].id, mqtt_node_id=node_id, name="N")
            )
        telemetry = TelemetryService(session)
        for minute, moisture in ((0, "40.0"), (30, "38.0"), (90, "35.0")):
            telemetry.record_reading(
                TelemetryReadingCreate(
                    node_id=nodes["finca-uts", "nodo-01"].id,
                    observed_at=T0 + timedelta(minutes=minute),
                    received_at=T0 + timedelta(minutes=minute),
                    seq=minute,
                    schema_version="telemetry.v2",
                    soil_moisture_pct=Decimal(moisture),
                )
            )


def test_readings_need_a_session(client, readings):
    assert client.get(RECENT, params={"node_id": "nodo-01"}).status_code == 401


def test_farmer_gets_recent_readings_of_own_node(client, readings, login):
    headers = login("luis@finca.co")
    response = client.get(RECENT, params={"node_id": "nodo-01", "limit": 2}, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["node_id"] == "nodo-01"
    assert [r["seq"] for r in body["readings"]] == [30, 90]
    assert body["readings"][-1]["soil_moisture_pct"] == 35.0
    after = {"node_id": "nodo-01", "after": "2026-11-18T12:30:00Z"}
    assert [
        r["seq"] for r in client.get(RECENT, params=after, headers=headers).json()["readings"]
    ] == [90]


def test_farmer_gets_404_for_a_node_of_another_farm(client, readings, login):
    headers = login("luis@finca.co")
    hidden = client.get(RECENT, params={"node_id": "nodo-09"}, headers=headers)
    missing = client.get(RECENT, params={"node_id": "nodo-77"}, headers=headers)
    other_farm = client.get(
        RECENT, params={"node_id": "nodo-01", "farm_id": "finca-dos"}, headers=headers
    )
    assert hidden.status_code == missing.status_code == other_farm.status_code == 404


def test_same_node_id_in_two_farms_needs_farm_id(client, readings, login):
    headers = login("ana@finca.co")
    ambiguous = client.get(RECENT, params={"node_id": "nodo-01"}, headers=headers)
    assert ambiguous.status_code == 400 and "farm_id" in ambiguous.json()["detail"]
    chosen = client.get(
        RECENT, params={"node_id": "nodo-01", "farm_id": "finca-dos"}, headers=headers
    )
    assert chosen.status_code == 200 and chosen.json()["readings"] == []


@pytest.mark.parametrize(
    ("params", "code"),
    [
        ({}, 400),
        ({"node_id": "nodo-01", "limit": 0}, 422),
        ({"node_id": "nodo-01", "limit": 721}, 422),
    ],
)
def test_recent_rejects_missing_node_or_limit_out_of_range(client, readings, login, params, code):
    assert client.get(RECENT, params=params, headers=login("luis@finca.co")).status_code == code


def history_params(**overrides):
    return {
        "node_id": "nodo-01",
        "variable": "soil_moisture_pct",
        "from": "2026-11-18T12:00:00Z",
        "to": "2026-11-19T12:00:00Z",
        **overrides,
    }


def test_history_groups_by_hour(client, readings, login):
    response = client.get(HISTORY, params=history_params(), headers=login("luis@finca.co"))
    assert response.status_code == 200
    body = response.json()
    assert (body["node_id"], body["unit"], body["interval"]) == ("nodo-01", "%", "1h")
    assert [(p["avg"], p["min"], p["max"]) for p in body["points"]] == [
        (39.0, 38.0, 40.0),
        (35.0, 35.0, 35.0),
    ]
    assert body["summary"] == {"avg": 37.67, "min": 35.0, "max": 40.0}


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"from": "2026-11-19T12:00:00Z", "to": "2026-11-18T12:00:00Z"}, 400),
        ({"to": "2027-02-17T12:00:01Z"}, 400),
        ({"variable": "soil_ph"}, 422),
        ({"node_id": "nodo-09"}, 404),
    ],
)
def test_history_rejects_bad_ranges_variables_and_hidden_nodes(
    client, readings, login, overrides, code
):
    params = history_params(**overrides)
    assert client.get(HISTORY, params=params, headers=login("luis@finca.co")).status_code == code


MANUAL = "/api/v1/telemetry/manual-readings"


def ph_body(**values) -> dict:
    return {
        "node_id": "nodo-01",
        "variable": "soil_ph",
        "value": 6.2,
        "measured_at": "2026-11-18T12:15:00Z",
        "notes": "Muestra a 20 cm",
    } | values


def test_manual_readings_need_a_session(client, readings):
    assert client.get(MANUAL).status_code == 401
    assert client.post(MANUAL, json=ph_body()).status_code == 401


def test_farmer_records_and_lists_ph_of_own_node(client, readings, login):
    headers = login("luis@finca.co")
    created = client.post(MANUAL, json=ph_body(), headers=headers)
    assert created.status_code == 201, created.text
    assert created.json() | {"id": 0} == {
        "id": 0,
        "node_id": "nodo-01",
        "variable": "soil_ph",
        "value": 6.2,
        "measured_at": "2026-11-18T12:15:00Z",
        "notes": "Muestra a 20 cm",
        "created_by": "Luis",
    }
    later = ph_body(value=5.8, measured_at="2026-11-18T13:00:00Z", notes=None)
    assert client.post(MANUAL, json=later, headers=headers).status_code == 201
    listed = client.get(MANUAL, params={"variable": "soil_ph", "limit": 10}, headers=headers)
    assert [r["value"] for r in listed.json()] == [5.8, 6.2]
    one = client.get(MANUAL, params={"limit": 1}, headers=headers).json()
    assert [r["value"] for r in one] == [5.8]


def test_farmer_cannot_record_or_see_ph_of_another_farm(client, readings, login):
    admin = login("ana@finca.co")
    other = ph_body(node_id="nodo-09")
    assert client.post(MANUAL, json=other, headers=admin).status_code == 201
    farmer = login("luis@finca.co")
    assert client.post(MANUAL, json=other, headers=farmer).status_code == 404
    assert client.get(MANUAL, headers=farmer).json() == []
    assert client.get(MANUAL, params={"node_id": "nodo-09"}, headers=farmer).status_code == 404
    assert client.get(MANUAL, params={"farm_id": "finca-dos"}, headers=farmer).status_code == 404
    seen_by_admin = client.get(MANUAL, params={"farm_id": "finca-dos"}, headers=admin).json()
    assert [r["node_id"] for r in seen_by_admin] == ["nodo-09"]


def test_admin_picks_the_farm_of_a_repeated_node_id(client, readings, login):
    admin = login("ana@finca.co")
    assert client.post(MANUAL, json=ph_body(), headers=admin).status_code == 400
    chosen = client.post(MANUAL, json=ph_body(), params={"farm_id": "finca-dos"}, headers=admin)
    assert chosen.status_code == 201
    assert client.get(MANUAL, params={"farm_id": "finca-uts"}, headers=admin).json() == []


@pytest.mark.parametrize(
    "values",
    [
        {"value": 14.5},
        {"value": -1},
        {"measured_at": "2999-01-01T00:00:00Z"},
        {"notes": "x" * 201},
        {"variable": "soil_moisture_pct"},
        {"farm_id": "finca-uts"},
    ],
)
def test_manual_reading_rejects_invalid_values(client, readings, login, values):
    response = client.post(MANUAL, json=ph_body(**values), headers=login("luis@finca.co"))
    assert response.status_code == 422


CALIBRATION = "/api/v1/telemetry/soil-calibration"


def test_anyone_on_the_farm_sees_the_calibration_but_not_another_farms(client, readings, login):
    farmer = login("luis@finca.co")
    response = client.get(CALIBRATION, params={"node_id": "nodo-01"}, headers=farmer)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "node_id": "nodo-01",
        "farm_id": "finca-uts",
        "dry_adc": 4095,
        "wet_adc": 1639,
        "source": "firmware",
        "updated_at": None,
    }
    hidden = client.get(CALIBRATION, params={"node_id": "nodo-09"}, headers=farmer)
    assert hidden.status_code == 404
    assert client.get(CALIBRATION, params={"node_id": "nodo-01"}).status_code == 401


def test_only_an_admin_corrects_or_resets_the_calibration(client, readings, login):
    params = {"node_id": "nodo-01", "farm_id": "finca-uts"}
    body = {"dry_adc": 3600, "wet_adc": 1200}
    farmer = login("luis@finca.co")
    assert client.put(CALIBRATION, params=params, json=body, headers=farmer).status_code == 403
    assert client.delete(CALIBRATION, params=params, headers=farmer).status_code == 403
    admin = login("ana@finca.co")
    saved = client.put(CALIBRATION, params=params, json=body, headers=admin)
    assert saved.status_code == 200, saved.text
    assert (saved.json()["source"], saved.json()["wet_adc"]) == ("manual", 1200)
    wrong = {"dry_adc": 1500, "wet_adc": 1200}
    assert client.put(CALIBRATION, params=params, json=wrong, headers=admin).status_code == 422
    reset = client.delete(CALIBRATION, params=params, headers=admin)
    assert (reset.status_code, reset.json()["source"], reset.json()["wet_adc"]) == (
        200,
        "auto",
        1639,
    )
