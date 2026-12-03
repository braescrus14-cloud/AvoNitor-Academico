"""Quién pasa por `MaintainerUser` y `AdminUser` (`deps.py`): el técnico de mantenimiento
[PROVISIONAL] hace lo de los nodos como un admin y nada más de lo reservado al admin."""

import uuid
from datetime import UTC, datetime

import pytest

from avonitor_core import config as core_config
from avonitor_core.config import CoreSettings
from avonitor_core.domains.devices.schemas import NodeCreate, NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.integrations import weather as provider
from avonitor_core.integrations.weather import WeatherProviderError

API = "/api/v1"
NOBODY = uuid.UUID(int=0)
CA = "-----BEGIN CERTIFICATE----- MIIBszCCAVmgAwIBAgIU -----END CERTIFICATE-----"
# Un cuadrado de unos 100 m en Piedecuesta, para el lindero de la finca.
BOUNDARY = {
    "type": "Polygon",
    "coordinates": [
        [[-73.0498, 7.0811], [-73.0489, 7.0811], [-73.0489, 7.082], [-73.0498, 7.082]]
        + [[-73.0498, 7.0811]]
    ],
}


@pytest.fixture
def site(db, technician, monkeypatch):
    """`Lote 1` con `nodo-01` en `finca-uts` y con `nodo-09` en `finca-dos`, que no es de
    nadie: el técnico la ve igual. El broker de los nodos configurado y Open-Meteo caído, para
    que nada salga a la red."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote 1"))
            farm = farms.get_farm(farm_id)
            devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
    settings = CoreSettings(node_mqtt_host="avonitor.emqxsl.com", node_mqtt_ca_cert=CA)
    monkeypatch.setattr(core_config, "settings", settings)

    def unavailable(latitude: float, longitude: float, *, past_days: int = 3) -> list:
        raise WeatherProviderError("Sin respuesta de open-meteo")

    monkeypatch.setattr(provider, "fetch_hourly", unavailable)


# Lo que hace el técnico como un admin, con lo que responde cuando lo deja pasar. La consulta
# de prueba al clima da 502 porque Open-Meteo está caído en `site`: ya pasó el permiso.
MAINTAINER_ROUTES = [
    (
        "post",
        f"{API}/devices",
        {"farm_id": "finca-dos", "plot": "Lote 1", "node_id": "nodo-05", "name": "Nodo 05"},
        201,
    ),
    ("patch", f"{API}/devices/nodo-09?farm_id=finca-dos", {"name": "Nodo norte"}, 200),
    ("post", f"{API}/devices/nodo-09/connection-code?farm_id=finca-dos", None, 200),
    ("get", f"{API}/devices/nodo-09/connection-check?farm_id=finca-dos", None, 200),
    ("get", f"{API}/system/sensors", None, 200),
    ("get", f"{API}/system/kit-catalog", None, 200),
    ("get", f"{API}/system/kits", None, 200),
    (
        "put",
        f"{API}/system/kits/nodo-09?farm_id=finca-dos",
        {"items": [{"model": "LDR", "count": 1}]},
        200,
    ),
    ("post", f"{API}/farms/finca-dos/features", {"kind": "boundary", "geometry": BOUNDARY}, 201),
    ("get", f"{API}/system/weather-service", None, 200),
    ("post", f"{API}/system/weather-service/check", None, 502),
]


@pytest.mark.parametrize(("method", "path", "body", "code"), MAINTAINER_ROUTES)
def test_a_technician_maintains_nodes_of_any_farm(client, site, login, method, path, body, code):
    response = client.request(method, path, headers=login("tec@finca.co"), json=body)
    assert response.status_code == code, response.text


@pytest.mark.parametrize(("method", "path", "body", "code"), MAINTAINER_ROUTES)
def test_a_farmer_cannot_maintain_nodes(client, site, login, method, path, body, code):
    assert client.request(method, path, json=body).status_code == 401
    response = client.request(method, path, headers=login("luis@finca.co"), json=body)
    assert response.status_code == 403


def test_a_technician_corrects_and_removes_what_it_marked(client, site, login):
    tecnico = login("tec@finca.co")
    features = f"{API}/farms/finca-dos/features"
    body = {"kind": "boundary", "geometry": BOUNDARY}
    saved = client.post(features, headers=tecnico, json=body).json()
    path = f"{features}/{saved['id']}"
    changed = client.patch(path, headers=tecnico, json={"name": "Lindero"})
    assert changed.status_code == 200 and changed.json()["name"] == "Lindero"
    assert client.delete(path, headers=tecnico).status_code == 204


def test_a_technician_still_gets_404_for_what_does_not_exist(client, site, login):
    tecnico = login("tec@finca.co")
    code = f"{API}/devices/nodo-01/connection-code"
    assert client.post(f"{code}?farm_id=finca-x", headers=tecnico).status_code == 404
    patched = client.patch(f"{API}/devices/nodo-77", headers=tecnico, json={"name": "X"})
    assert patched.status_code == 404
    assert client.get(f"{API}/system/kits?farm_id=finca-x", headers=tecnico).status_code == 404


def test_a_technician_sees_every_farm(client, site, login):
    tecnico = login("tec@finca.co")
    assert client.get(f"{API}/auth/me", headers=tecnico).json()["role"] == "technician"
    farms = client.get(f"{API}/farms", headers=tecnico).json()
    assert {farm["id"] for farm in farms} == {"finca-uts", "finca-dos"}
    nodes = client.get(f"{API}/devices", headers=tecnico).json()
    assert {node["node_id"] for node in nodes} == {"nodo-01", "nodo-09"}


# Lo que sigue siendo solo del admin: usuarios, fincas y lotes, bombas, reglas de alerta, los
# ajustes de riego de RF-20 y la calibración de la sonda.
ADMIN_ROUTES = [
    ("get", f"{API}/users", None),
    (
        "post",
        f"{API}/users",
        {
            "name": "Eva",
            "email": "eva@finca.co",
            "role": "technician",
            "password": "temporal-de-prueba-1",
            "farm_ids": [],
        },
    ),
    ("patch", f"{API}/users/{NOBODY}", {"name": "X"}),
    ("put", f"{API}/users/{NOBODY}/farms", {"farm_ids": ["finca-uts"]}),
    ("delete", f"{API}/users/{NOBODY}", None),
    (
        "post",
        f"{API}/farms",
        {
            "id": "finca-norte",
            "name": "Finca Norte",
            "municipality": "Lebrija, Santander",
            "latitude": 7.11,
            "longitude": -73.22,
        },
    ),
    ("patch", f"{API}/farms/finca-uts", {"name": "X"}),
    ("post", f"{API}/farms/finca-uts/plots", {"name": "Lote 2"}),
    ("patch", f"{API}/farms/finca-uts/plots/Lote 1", {"area_ha": 2}),
    ("delete", f"{API}/farms/finca-uts/plots/Lote 1", None),
    ("post", f"{API}/water/pumps?farm_id=finca-uts", {"name": "Pozo", "source_kind": "well"}),
    ("patch", f"{API}/water/pumps/1", {"name": "Otro"}),
    ("patch", f"{API}/alerts/rules/{NOBODY}", {"is_active": False}),
    (
        "patch",
        f"{API}/irrigation/nodes/nodo-01/settings?farm_id=finca-uts",
        {"max_duration_s": 600},
    ),
    (
        "put",
        f"{API}/telemetry/soil-calibration?node_id=nodo-01&farm_id=finca-uts",
        {"dry_adc": 3600, "wet_adc": 1200},
    ),
    ("delete", f"{API}/telemetry/soil-calibration?node_id=nodo-01&farm_id=finca-uts", None),
]


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ROUTES)
def test_a_technician_cannot_do_what_is_only_for_an_admin(client, site, login, method, path, body):
    response = client.request(method, path, headers=login("tec@finca.co"), json=body)
    assert response.status_code == 403, response.text


def test_a_technician_uses_what_anyone_on_the_farm_can(client, site, login):
    # Ve todas las fincas, así que el modo automático lo cambia en cualquiera (RF-15).
    path = f"{API}/irrigation/nodes/nodo-09/settings?farm_id=finca-dos"
    response = client.patch(path, headers=login("tec@finca.co"), json={"automatic_mode": True})
    assert response.status_code == 200, response.text
    assert response.json()["automatic_mode"] is True


def test_a_technician_irrigates_any_farm_by_hand(client, db, site, login):
    # Lo confirmó la coordinación (2026-11-28): el técnico riega a mano en cualquier finca,
    # para probar la válvula al instalar o reparar un nodo. La orden queda a su nombre.
    with db() as session:
        devices = DeviceService(session)
        node = next(n for n in devices.list_nodes("finca-dos") if n.mqtt_node_id == "nodo-09")
        devices.update_status(node.id, NodeStatusUpdate(online=True, received_at=datetime.now(UTC)))
    headers = login("tec@finca.co")
    path = f"{API}/irrigation/nodes/nodo-09/commands?farm_id=finca-dos"
    started = client.post(path, headers=headers, json={"action": "start", "duration_s": 60})
    assert started.status_code == 202, started.text
    order = started.json()
    assert (order["origin"], order["status"], order["requested_by"]) == ("manual", "pending", "Tec")
    stopped = client.post(path, headers=headers, json={"action": "stop"})
    assert stopped.status_code == 202, stopped.text
