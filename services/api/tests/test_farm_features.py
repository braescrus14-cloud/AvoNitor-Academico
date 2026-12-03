FARMS = "/api/v1/farms"
FEATURES = f"{FARMS}/finca-uts/features"

# Unos 100 m por lado en Piedecuesta: 0,0009° de latitud y de longitud.
SIDE = 0.0009


def square(scale: float = 1.0, east: float = 0.0) -> dict:
    lon, lat, side = -73.0498 + east, 7.0811, SIDE * scale
    corners = [(0, 0), (side, 0), (side, side), (0, side), (0, 0)]
    return {"type": "Polygon", "coordinates": [[[lon + x, lat + y] for x, y in corners]]}


def test_admin_marks_the_outline_of_a_plot_and_the_farmer_sees_it(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    client.post(f"{FARMS}/finca-uts/plots", headers=admin, json={"name": "Lote sur"})
    body = {"kind": "plot", "plot": "Lote sur", "geometry": square(), "accuracy_m": 4.2}
    created = client.post(FEATURES, headers=admin, json=body)
    assert created.status_code == 201, created.text
    feature = created.json()
    assert feature["plot"] == "Lote sur" and feature["accuracy_m"] == 4.2
    assert 0.95 < feature["area_ha"] < 1.05 and feature["warnings"] == []
    assert client.get(FEATURES, headers=farmer).json() == [feature]
    plots = client.get(f"{FARMS}/finca-uts/plots", headers=farmer).json()
    assert plots[0]["area_ha"] == round(feature["area_ha"], 2)


def test_the_gps_accuracy_of_the_browser_is_kept_to_the_centimeter(client, world, login):
    # El navegador da la precisión con todos sus decimales; antes daba 500 al crear y corregir.
    admin = login("ana@finca.co")
    body = {"kind": "boundary", "geometry": square(), "accuracy_m": 4.837}
    created = client.post(FEATURES, headers=admin, json=body)
    assert created.status_code == 201, created.text
    assert created.json()["accuracy_m"] == 4.84
    path = f"{FEATURES}/{created.json()['id']}"
    changed = client.patch(path, headers=admin, json={"accuracy_m": 12.3456})
    assert changed.status_code == 200, changed.text
    assert changed.json()["accuracy_m"] == 12.35


def test_only_an_admin_marks_changes_or_removes(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    body = {"kind": "boundary", "geometry": square()}
    assert client.post(FEATURES, json=body).status_code == 401
    assert client.post(FEATURES, headers=farmer, json=body).status_code == 403
    saved = client.post(FEATURES, headers=admin, json=body).json()
    path = f"{FEATURES}/{saved['id']}"
    assert client.patch(path, headers=farmer, json={"name": "Lindero"}).status_code == 403
    assert client.delete(path, headers=farmer).status_code == 403
    assert client.get(FEATURES, headers=farmer).json()[0]["id"] == saved["id"]


def test_a_farm_the_user_does_not_see_answers_404(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    saved = client.post(
        f"{FARMS}/finca-dos/features",
        headers=admin,
        json={"kind": "boundary", "geometry": square()},
    ).json()
    assert client.get(f"{FARMS}/finca-dos/features", headers=farmer).status_code == 404
    assert client.get(f"{FARMS}/no-existe/features", headers=admin).status_code == 404
    # El elemento de otra finca no se alcanza cambiando la finca de la ruta.
    other = f"{FEATURES}/{saved['id']}"
    assert client.patch(other, headers=admin, json={"name": "x"}).status_code == 404
    assert client.delete(other, headers=admin).status_code == 404


def test_bad_shapes_duplicates_and_missing_plots_are_explained(client, world, login):
    admin = login("ana@finca.co")
    point = {"type": "Point", "coordinates": [-73.0498, 7.0811]}
    wrong = client.post(FEATURES, headers=admin, json={"kind": "main_line", "geometry": point})
    assert wrong.status_code == 422 and "LineString" in wrong.json()["detail"]
    open_ring = {"type": "Polygon", "coordinates": [square()["coordinates"][0][:-1]]}
    assert (
        client.post(
            FEATURES, headers=admin, json={"kind": "boundary", "geometry": open_ring}
        ).status_code
        == 422
    )
    missing = {"kind": "valve", "plot": "Lote 9", "geometry": point}
    assert client.post(FEATURES, headers=admin, json=missing).status_code == 404
    client.post(FEATURES, headers=admin, json={"kind": "boundary", "geometry": square()})
    again = client.post(FEATURES, headers=admin, json={"kind": "boundary", "geometry": square()})
    assert again.status_code == 409 and "lindero" in again.json()["detail"]


def test_admin_corrects_and_removes_a_feature_with_its_warnings(client, world, login):
    admin = login("ana@finca.co")
    client.post(FEATURES, headers=admin, json={"kind": "boundary", "geometry": square()})
    point = {"type": "Point", "coordinates": [-73.0498 + SIDE / 2, 7.0811 + SIDE / 2]}
    valve = client.post(FEATURES, headers=admin, json={"kind": "valve", "geometry": point}).json()
    assert valve["warnings"] == []
    path = f"{FEATURES}/{valve['id']}"
    away = {"type": "Point", "coordinates": [-73.0498 + 3 * SIDE, 7.0811]}
    moved = client.patch(path, headers=admin, json={"geometry": away, "name": "Válvula 1"})
    assert moved.status_code == 200
    assert moved.json()["warnings"] == ["Se sale del lindero de la finca"]
    assert moved.json()["name"] == "Válvula 1"
    line = {"type": "LineString", "coordinates": [[-73.0498, 7.0811], [-73.0497, 7.0811]]}
    assert client.patch(path, headers=admin, json={"geometry": line}).status_code == 422
    assert client.delete(path, headers=admin).status_code == 204
    assert [f["kind"] for f in client.get(FEATURES, headers=admin).json()] == ["boundary"]


def test_the_site_of_a_node_names_the_node_and_takes_its_plot(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    for plot in ("Lote sur", "Lote norte"):
        client.post(f"{FARMS}/finca-uts/plots", headers=admin, json={"name": plot})
    for node, plot in (("nodo-01", "Lote sur"), ("nodo-02", "Lote norte")):
        body = {"farm_id": "finca-uts", "plot": plot, "node_id": node, "name": node}
        assert client.post("/api/v1/devices", headers=admin, json=body).status_code == 201
    point = {"type": "Point", "coordinates": [-73.0498, 7.0811]}
    site = {"kind": "node_site", "node": "nodo-01", "geometry": point}

    created = client.post(FEATURES, headers=admin, json=site)
    assert created.status_code == 201, created.text
    assert (created.json()["node"], created.json()["plot"]) == ("nodo-01", "Lote sur")
    assert client.get(FEATURES, headers=farmer).json()[0]["node"] == "nodo-01"
    assert client.post(FEATURES, headers=admin, json=site).status_code == 409
    path = f"{FEATURES}/{created.json()['id']}"
    swapped = client.patch(path, headers=admin, json={"node": "nodo-02"})
    assert (swapped.json()["node"], swapped.json()["plot"]) == ("nodo-02", "Lote norte")

    unknown = client.post(FEATURES, headers=admin, json={**site, "node": "nodo-09"})
    assert unknown.status_code == 404
    valve = client.post(FEATURES, headers=admin, json={**site, "kind": "valve"})
    assert valve.status_code == 422 and "sitio de un nodo" in valve.json()["detail"]
    assert client.patch(path, headers=admin, json={"node": "nodo-09"}).status_code == 404
