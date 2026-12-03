from avonitor_core.domains.alerts.defaults import DEFAULT_RULES
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.farms.service import FarmService

FARMS = "/api/v1/farms"


def test_farms_need_a_session(client, world):
    assert client.get(FARMS).status_code == 401


def test_farmer_sees_only_assigned_farm(client, world, login):
    response = client.get(FARMS, headers=login("luis@finca.co"))
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "finca-uts",
            "name": "Finca UTS",
            "municipality": "Piedecuesta, Santander",
            "latitude": 7.0811,
            "longitude": -73.0498,
        }
    ]


def test_admin_sees_every_farm(client, world, login):
    response = client.get(FARMS, headers=login("ana@finca.co"))
    assert [farm["id"] for farm in response.json()] == ["finca-dos", "finca-uts"]


NEW_FARM = {
    "id": "finca-norte",
    "name": "Finca Norte",
    "municipality": "Lebrija, Santander",
    "latitude": 7.11,
    "longitude": -73.22,
}


def test_admin_creates_a_farm_with_its_alert_rules(client, world, login, db):
    admin = login("ana@finca.co")
    response = client.post(FARMS, headers=admin, json=NEW_FARM)
    assert response.status_code == 201
    assert response.json()["id"] == "finca-norte"
    with db() as session:
        farm = FarmService(session).get_farm("finca-norte")
        assert len(AlertService(session).rules_of_farm(farm.id)) == len(DEFAULT_RULES)
    assert client.post(FARMS, headers=admin, json=NEW_FARM).status_code == 409


def test_only_an_admin_creates_farms_and_plots(client, world, login):
    farmer = login("luis@finca.co")
    assert client.post(FARMS, json=NEW_FARM).status_code == 401
    assert client.post(FARMS, headers=farmer, json=NEW_FARM).status_code == 403
    plot = {"name": "Lote sur"}
    assert client.post(f"{FARMS}/finca-uts/plots", headers=farmer, json=plot).status_code == 403
    assert "finca-norte" not in client.get(FARMS, headers=login("ana@finca.co")).text


def test_a_bad_farm_id_is_explained_in_spanish(client, world, login):
    body = {**NEW_FARM, "id": "Finca Norte"}
    response = client.post(FARMS, headers=login("ana@finca.co"), json=body)
    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"].startswith("Identificador:")


def test_admin_adds_plots_and_the_farmer_of_the_farm_sees_them(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    body = {"name": "Lote sur", "area_ha": 1.5, "variety": "Hass"}
    response = client.post(f"{FARMS}/finca-uts/plots", headers=admin, json=body)
    assert response.status_code == 201
    assert client.post(f"{FARMS}/finca-uts/plots", headers=admin, json=body).status_code == 409
    missing = client.post(f"{FARMS}/no-existe/plots", headers=admin, json=body)
    assert missing.status_code == 404
    plots = client.get(f"{FARMS}/finca-uts/plots", headers=farmer).json()
    assert {"name": "Lote sur", "area_ha": 1.5, "variety": "Hass"} in plots
    assert client.get(f"{FARMS}/finca-dos/plots", headers=farmer).status_code == 404


def test_an_area_the_column_cannot_hold_is_refused(client, world, login):
    # `plots.area_ha` es NUMERIC(10,2): en PostgreSQL un área de 1e9 respondía 500.
    body = {"name": "Lote enorme", "area_ha": 1_000_000_000}
    response = client.post(f"{FARMS}/finca-uts/plots", headers=login("ana@finca.co"), json=body)
    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"].startswith("Área: ")
    assert "digit" not in response.json()["detail"][0]["msg"]


def test_admin_edits_a_farm_and_its_farmer_sees_the_change(client, world, login):
    body = {"name": "Finca editada", "latitude": 7.2}
    response = client.patch(f"{FARMS}/finca-uts", headers=login("ana@finca.co"), json=body)
    assert response.status_code == 200
    [seen] = client.get(FARMS, headers=login("luis@finca.co")).json()
    assert (seen["id"], seen["name"], seen["latitude"]) == ("finca-uts", "Finca editada", 7.2)
    assert seen["municipality"] == "Piedecuesta, Santander"


def test_only_an_admin_edits_farms_and_the_topic_id_never_changes(client, world, login):
    admin = login("ana@finca.co")
    path = f"{FARMS}/finca-uts"
    assert client.patch(path, json={"name": "X"}).status_code == 401
    assert client.patch(path, headers=login("luis@finca.co"), json={"name": "X"}).status_code == 403
    assert client.patch(path, headers=admin, json={"id": "otra"}).status_code == 422
    assert client.patch(path, headers=admin, json={"latitude": 95}).status_code == 422
    assert client.patch(f"{FARMS}/no-existe", headers=admin, json={"name": "X"}).status_code == 404


def test_admin_edits_a_plot_and_its_farmer_sees_the_change(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    body = {"name": "Lote sur", "area_ha": 1.5, "variety": "Hass"}
    client.post(f"{FARMS}/finca-uts/plots", headers=admin, json=body)
    path = f"{FARMS}/finca-uts/plots/Lote sur"
    changed = client.patch(path, headers=admin, json={"name": "Lote bajo", "variety": "Lorena"})
    assert changed.status_code == 200, changed.text
    assert changed.json() == {"name": "Lote bajo", "area_ha": 1.5, "variety": "Lorena"}
    plots = client.get(f"{FARMS}/finca-uts/plots", headers=farmer).json()
    assert plots == [{"name": "Lote bajo", "area_ha": 1.5, "variety": "Lorena"}]


def test_only_an_admin_edits_or_removes_plots(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    for name in ("Lote sur", "Lote norte"):
        client.post(f"{FARMS}/finca-uts/plots", headers=admin, json={"name": name})
    path = f"{FARMS}/finca-uts/plots/Lote sur"
    assert client.patch(path, json={"area_ha": 2}).status_code == 401
    assert client.patch(path, headers=farmer, json={"area_ha": 2}).status_code == 403
    assert client.delete(path, headers=farmer).status_code == 403
    assert client.patch(path, headers=admin, json={"name": "Lote norte"}).status_code == 409
    assert client.patch(path, headers=admin, json={"area_ha": 0}).status_code == 422
    missing = f"{FARMS}/finca-uts/plots/Lote 9"
    assert client.patch(missing, headers=admin, json={"area_ha": 2}).status_code == 404
    assert client.delete(missing, headers=admin).status_code == 404


def test_a_plot_is_removed_only_when_it_has_no_nodes(client, world, login):
    admin = login("ana@finca.co")
    for name in ("Lote sur", "Lote norte"):
        client.post(f"{FARMS}/finca-uts/plots", headers=admin, json={"name": name})
    node = {"farm_id": "finca-uts", "plot": "Lote sur", "node_id": "nodo-01", "name": "Nodo 01"}
    assert client.post("/api/v1/devices", headers=admin, json=node).status_code == 201
    busy = client.delete(f"{FARMS}/finca-uts/plots/Lote sur", headers=admin)
    assert busy.status_code == 409 and "nodo-01" in busy.json()["detail"]
    assert client.delete(f"{FARMS}/finca-uts/plots/Lote norte", headers=admin).status_code == 204
    names = [p["name"] for p in client.get(f"{FARMS}/finca-uts/plots", headers=admin).json()]
    assert names == ["Lote sur"]
