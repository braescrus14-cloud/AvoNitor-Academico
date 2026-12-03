from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService

DEVICES = "/api/v1/devices"


@pytest.fixture
def nodes(db, world):
    """`nodo-01` en `finca-uts`, con estado y una lectura reciente; `nodo-09` en `finca-dos`."""
    now = datetime.now(UTC)
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote norte"))
            node = devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
            if node_id == "nodo-01":
                devices.update_status(
                    node.id,
                    NodeStatusUpdate(online=True, firmware_version="1.5.0", received_at=now),
                )
                TelemetryService(session).record_reading(
                    TelemetryReadingCreate(
                        node_id=node.id,
                        observed_at=now - timedelta(minutes=1),
                        received_at=now - timedelta(minutes=1),
                        seq=7,
                        schema_version="telemetry.v2",
                        soil_moisture_pct=Decimal("38.5"),
                        light_detected=True,
                        rssi_dbm=-67,
                    )
                )


def test_devices_need_a_session(client, nodes):
    assert client.get(DEVICES).status_code == 401


def test_farmer_sees_only_nodes_of_assigned_farm(client, nodes, login):
    response = client.get(DEVICES, headers=login("luis@finca.co"))
    assert response.status_code == 200
    [device] = response.json()
    assert (device["node_id"], device["farm_id"], device["lot"]) == (
        "nodo-01",
        "finca-uts",
        "Lote norte",
    )
    assert device["online"] is True and device["rssi_dbm"] == -67
    reading = device["latest_reading"]
    assert reading["soil_moisture_pct"] == 38.5 and reading["stale"] is False
    assert reading["ts"].endswith("Z")


def test_farmer_gets_404_for_a_farm_not_assigned(client, nodes, login):
    headers = login("luis@finca.co")
    other = client.get(DEVICES, params={"farm_id": "finca-dos"}, headers=headers)
    missing = client.get(DEVICES, params={"farm_id": "no-existe"}, headers=headers)
    assert other.status_code == missing.status_code == 404
    assert "nodo-09" not in other.text


def test_admin_sees_every_node_and_can_filter_by_farm(client, nodes, login):
    headers = login("ana@finca.co")
    everything = client.get(DEVICES, headers=headers).json()
    assert {d["node_id"] for d in everything} == {"nodo-01", "nodo-09"}
    only_dos = client.get(DEVICES, params={"farm_id": "finca-dos"}, headers=headers).json()
    assert [(d["node_id"], d["latest_reading"]) for d in only_dos] == [("nodo-09", None)]


SENSORS = "/api/v1/system/sensors"


def test_sensor_health_needs_a_session(client, nodes):
    assert client.get(SENSORS).status_code == 401


def test_farmer_cannot_see_sensor_health(client, nodes, login):
    assert client.get(SENSORS, headers=login("luis@finca.co")).status_code == 403


def test_admin_sees_sensor_health_of_every_farm(client, nodes, login):
    response = client.get(SENSORS, headers=login("ana@finca.co"))
    assert response.status_code == 200
    by_node = {node["node_id"]: node for node in response.json()}
    assert set(by_node) == {"nodo-01", "nodo-09"}
    live, never = by_node["nodo-01"], by_node["nodo-09"]
    assert (live["online"], live["readings_last_hour"], live["rssi_dbm"]) == (True, 1, -67)
    assert live["expected_readings_per_hour"] == 60 and live["packet_loss_pct"] == 0.0
    soil = next(sensor for sensor in live["sensors"] if sensor["key"] == "soil")
    assert soil == {
        "key": "soil",
        "label": "Humedad del suelo",
        "model": "YL-100",
        "value": 38.5,
        "unit": "%",
        "status": "ok",
    }
    assert {s["status"] for s in never["sensors"]} == {"offline"}
    assert never["packet_loss_pct"] is None and never["last_seen_at"] is None


def new_node(**changes) -> dict:
    return {
        "farm_id": "finca-uts",
        "plot": "Lote norte",
        "node_id": "nodo-07",
        "name": "Nodo 07",
        **changes,
    }


def test_admin_registers_a_node_and_the_farmer_sees_it(client, nodes, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    body = new_node(latitude=7.08, longitude=-73.05)
    response = client.post(DEVICES, headers=admin, json=body)
    assert response.status_code == 201
    assert response.json() == {
        "node_id": "nodo-07",
        "farm_id": "finca-uts",
        "name": "Nodo 07",
        "lot": "Lote norte",
    }
    listed = client.get(DEVICES, headers=farmer).json()
    assert "nodo-07" in [node["node_id"] for node in listed]
    assert client.post(DEVICES, headers=admin, json=body).status_code == 409


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"plot": "Lote que no existe"}, 404),
        ({"farm_id": "no-existe"}, 404),
        ({"node_id": "Nodo 7"}, 422),
        ({"latitude": 7.08}, 422),
    ],
)
def test_a_bad_node_is_refused(client, nodes, login, changes, code):
    admin = login("ana@finca.co")
    response = client.post(DEVICES, headers=admin, json=new_node(**changes))
    assert response.status_code == code
    assert "nodo-07" not in client.get(DEVICES, headers=admin).text


def test_only_an_admin_registers_nodes(client, nodes, login):
    assert client.post(DEVICES, json=new_node()).status_code == 401
    response = client.post(DEVICES, headers=login("luis@finca.co"), json=new_node())
    assert response.status_code == 403


def test_a_single_coordinate_is_explained_in_spanish(client, nodes, login):
    response = client.post(DEVICES, headers=login("ana@finca.co"), json=new_node(latitude=7.08))
    assert [error["msg"] for error in response.json()["detail"]] == [
        "La latitud y la longitud del nodo van juntas o ninguna"
    ]


def test_admin_edits_a_node_and_the_farmer_sees_the_change(client, nodes, login, db):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    with db() as session:
        FarmService(session).add_plot("finca-uts", PlotCreate(name="Lote sur"))
    body = {"name": "Nodo del pozo", "plot": "Lote sur", "latitude": 7.08, "longitude": -73.05}
    response = client.patch(f"{DEVICES}/nodo-01", headers=admin, json=body)
    assert response.status_code == 200
    assert response.json() == {
        "node_id": "nodo-01",
        "farm_id": "finca-uts",
        "name": "Nodo del pozo",
        "lot": "Lote sur",
    }
    seen = next(n for n in client.get(DEVICES, headers=farmer).json() if n["node_id"] == "nodo-01")
    assert (seen["name"], seen["lot"], seen["latitude"]) == ("Nodo del pozo", "Lote sur", 7.08)


def test_only_an_admin_edits_nodes(client, nodes, login):
    assert client.patch(f"{DEVICES}/nodo-01", json={"name": "X"}).status_code == 401
    farmer = login("luis@finca.co")
    assert client.patch(f"{DEVICES}/nodo-01", headers=farmer, json={"name": "X"}).status_code == 403
    assert client.get(DEVICES, headers=farmer).json()[0]["name"] == "nodo-01"


@pytest.mark.parametrize(
    ("node_id", "body", "code"),
    [
        ("no-existe", {"name": "X"}, 404),
        ("nodo-01", {"plot": "Lote que no existe"}, 400),
        ("nodo-01", {"node_id": "nodo-99"}, 422),
        ("nodo-01", {"latitude": 7.08}, 422),
        ("nodo-01", {"name": ""}, 422),
    ],
)
def test_a_bad_node_edit_is_refused(client, nodes, login, node_id, body, code):
    admin = login("ana@finca.co")
    response = client.patch(f"{DEVICES}/{node_id}", headers=admin, json=body)
    assert response.status_code == code
    node = next(n for n in client.get(DEVICES, headers=admin).json() if n["node_id"] == "nodo-01")
    assert (node["name"], node["lot"]) == ("nodo-01", "Lote norte")


KITS = "/api/v1/system/kits"


def test_only_an_admin_sees_the_catalog_and_the_kits(client, nodes, login):
    farmer = login("luis@finca.co")
    assert client.get("/api/v1/system/kit-catalog", headers=farmer).status_code == 403
    assert client.get(KITS, headers=farmer).status_code == 403
    body = {"items": [{"model": "LDR", "count": 1}]}
    assert client.put(f"{KITS}/nodo-01", json=body, headers=farmer).status_code == 403


def test_catalog_lists_components_with_their_specs(client, nodes, login):
    response = client.get("/api/v1/system/kit-catalog", headers=login("ana@finca.co"))
    assert response.status_code == 200
    soil = next(c for c in response.json() if c["model"] == "YL-100")
    assert soil["max_per_node"] == 2
    assert {"label": "Pin", "value": "GPIO 34"} in soil["specs"]


def test_admin_defines_a_kit_and_sees_it_in_the_list(client, nodes, login):
    admin = login("ana@finca.co")
    body = {"items": [{"model": "YL-100", "count": 2}, {"model": "DHT22", "count": 1}]}
    response = client.put(f"{KITS}/nodo-01", json=body, headers=admin)
    assert response.status_code == 200
    assert response.json()["defined"] is True
    assert [s["key"] for s in response.json()["sensors"]] == ["soil_1", "soil_2", "air"]
    by_node = {kit["node_id"]: kit for kit in client.get(KITS, headers=admin).json()}
    assert (by_node["nodo-01"]["farm_id"], by_node["nodo-01"]["defined"]) == ("finca-uts", True)
    # El otro nodo sigue con el kit de fábrica.
    assert by_node["nodo-09"]["defined"] is False


@pytest.mark.parametrize(
    ("items", "message"),
    [
        ([{"model": "SHT31", "count": 1}], "no está en el catálogo"),
        ([{"model": "DHT22", "count": 2}], "como mucho 1 DHT22"),
    ],
)
def test_an_invalid_kit_is_rejected(client, nodes, login, items, message):
    response = client.put(f"{KITS}/nodo-01", json={"items": items}, headers=login("ana@finca.co"))
    assert response.status_code == 422
    assert message in response.text


def test_kit_of_an_unknown_node_is_404(client, nodes, login):
    body = {"items": [{"model": "LDR", "count": 1}]}
    response = client.put(f"{KITS}/nodo-77", json=body, headers=login("ana@finca.co"))
    assert response.status_code == 404
