import pytest

from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService

PUMPS = "/api/v1/water/pumps"


@pytest.fixture
def nodes(db, world) -> None:
    """`nodo-01` en finca-uts y `nodo-09` en finca-dos."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for mqtt_farm_id, mqtt_node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(mqtt_farm_id)
            plot = farms.add_plot(mqtt_farm_id, PlotCreate(name="Lote"))
            devices.register_node(
                NodeCreate(
                    farm_id=farm.id, plot_id=plot.id, mqtt_node_id=mqtt_node_id, name=mqtt_node_id
                )
            )


def create_well(client, login, farm_id="finca-uts", **fields):
    body = {
        "name": "Pozo",
        "source_kind": "well",
        "source_capacity_l": 10000,
        "node_ids": ["nodo-01"],
        **fields,
    }
    return client.post(f"{PUMPS}?farm_id={farm_id}", json=body, headers=login("ana@finca.co"))


def test_the_admin_registers_a_pump_with_the_public_ids(client, login, nodes):
    response = create_well(client, login)
    assert response.status_code == 201, response.text
    pump = response.json()
    assert (pump["farm_id"], pump["node_ids"], pump["level"], pump["water_today_l"]) == (
        "finca-uts",
        ["nodo-01"],
        None,
        0,
    )


def test_a_farmer_can_not_register_or_change_a_pump(client, login, nodes):
    farmer = login("luis@finca.co")
    body = {"name": "Pozo", "source_kind": "well"}
    assert client.post(f"{PUMPS}?farm_id=finca-uts", json=body, headers=farmer).status_code == 403
    pump_id = create_well(client, login).json()["id"]
    changed = client.patch(f"{PUMPS}/{pump_id}", json={"name": "Otro"}, headers=farmer)
    assert changed.status_code == 403


def test_a_node_of_another_farm_a_repeated_name_and_capacity_in_the_network_are_refused(
    client, login, nodes
):
    assert create_well(client, login, node_ids=["nodo-09"]).status_code == 422
    assert create_well(client, login).status_code == 201
    assert create_well(client, login).status_code == 409
    network = create_well(client, login, name="Red", source_kind="network")
    assert network.status_code == 422
    assert "red no lleva capacidad" in network.json()["detail"]


def test_the_farmer_sees_and_measures_only_the_pumps_of_his_farm(client, login, nodes):
    own = create_well(client, login).json()
    other = create_well(client, login, farm_id="finca-dos", node_ids=["nodo-09"]).json()
    farmer = login("luis@finca.co")
    assert [p["id"] for p in client.get(PUMPS, headers=farmer).json()] == [own["id"]]
    level = {"level_l": 6000, "measured_at": "2026-11-20T12:00:00Z"}
    measured = client.post(f"{PUMPS}/{own['id']}/levels", json=level, headers=farmer)
    assert measured.status_code == 201, measured.text
    assert measured.json()["level"]["available_pct"] == 60.0
    # Lo de otra finca responde igual que lo que no existe.
    assert (
        client.post(f"{PUMPS}/{other['id']}/levels", json=level, headers=farmer).status_code == 404
    )
    assert client.get(f"{PUMPS}/{other['id']}/history", headers=farmer).status_code == 404
    assert client.get(f"{PUMPS}?farm_id=finca-dos", headers=farmer).status_code == 404


def test_the_history_has_one_value_per_day(client, login, nodes):
    pump_id = create_well(client, login).json()["id"]
    response = client.get(f"{PUMPS}/{pump_id}/history?days=3", headers=login("ana@finca.co"))
    assert response.status_code == 200
    assert [day["water_l"] for day in response.json()["days"]] == [0, 0, 0]
    too_long = client.get(f"{PUMPS}/{pump_id}/history?days=90", headers=login("ana@finca.co"))
    assert too_long.status_code == 422


def test_the_admin_moves_the_nodes_of_a_pump(client, login, nodes):
    pump_id = create_well(client, login).json()["id"]
    admin = login("ana@finca.co")
    response = client.patch(f"{PUMPS}/{pump_id}", json={"node_ids": []}, headers=admin)
    assert response.status_code == 200
    assert response.json()["node_ids"] == []
