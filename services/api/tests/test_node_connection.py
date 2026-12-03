import base64
from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core import config as core_config
from avonitor_core.config import CoreSettings
from avonitor_core.domains.devices.schemas import NodeStatusUpdate
from avonitor_core.domains.devices.service import DeviceService

DEVICES = "/api/v1/devices"
CA = "-----BEGIN CERTIFICATE----- MIIBszCCAVmgAwIBAgIU -----END CERTIFICATE-----"


@pytest.fixture
def broker(monkeypatch):
    settings = CoreSettings(node_mqtt_host="avonitor.emqxsl.com", node_mqtt_ca_cert=CA)
    monkeypatch.setattr(core_config, "settings", settings)
    return settings


@pytest.fixture
def nodes(client, world, login):
    """`nodo-01` en las dos fincas: el id solo es único dentro de su finca."""
    admin = login("ana@finca.co")
    for farm in ("finca-uts", "finca-dos"):
        client.post(f"/api/v1/farms/{farm}/plots", headers=admin, json={"name": "Lote 1"})
        body = {"farm_id": farm, "plot": "Lote 1", "node_id": "nodo-01", "name": "Nodo 01"}
        assert client.post(DEVICES, headers=admin, json=body).status_code == 201
    return admin


def code_path(farm: str = "finca-uts", node: str = "nodo-01") -> str:
    return f"{DEVICES}/{node}/connection-code?farm_id={farm}"


def test_admin_gets_a_code_that_is_never_cached(client, broker, nodes):
    response = client.post(code_path(), headers=nodes)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert (body["username"], body["broker_host"], body["tls"]) == (
        "nodo-01",
        "avonitor.emqxsl.com",
        True,
    )
    encoded = body["code"].removeprefix("AVN1.")
    fields = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode().split("\n")
    assert fields[3:6] == [body["password"], "finca-uts", "nodo-01"]
    assert client.post(code_path(), headers=nodes).json()["password"] != body["password"]


def test_only_an_admin_and_only_for_a_node_it_sees(client, broker, nodes, login):
    farmer = login("luis@finca.co")
    assert client.post(code_path()).status_code == 401
    assert client.post(code_path(), headers=farmer).status_code == 403
    check = f"{DEVICES}/nodo-01/connection-check?farm_id=finca-uts"
    assert client.get(check, headers=farmer).status_code == 403
    assert client.post(code_path(node="nodo-09"), headers=nodes).status_code == 404
    assert client.post(code_path(farm="finca-x"), headers=nodes).status_code == 404
    assert client.post(code_path(farm="Finca X"), headers=nodes).status_code == 422


def test_without_the_broker_of_the_nodes_it_says_what_is_missing(client, world, nodes, monkeypatch):
    monkeypatch.setattr(core_config, "settings", CoreSettings(node_mqtt_host=""))
    response = client.post(code_path(), headers=nodes)
    assert response.status_code == 503
    assert "NODE_MQTT_HOST" in response.json()["detail"]


def test_the_check_follows_the_node_of_that_farm(client, broker, nodes, db):
    since = datetime.now(UTC) - timedelta(minutes=1)
    path = f"{DEVICES}/nodo-01/connection-check"
    params = {"farm_id": "finca-uts", "since": since.isoformat()}
    waiting = client.get(path, headers=nodes, params=params).json()
    assert waiting["status"] == "waiting"
    assert [step["key"] for step in waiting["steps"]] == ["server", "reading", "sensors", "signal"]

    with db() as session:
        node = DeviceService(session).resolve_node("finca-dos", "nodo-01")
        now = datetime.now(UTC)
        DeviceService(session).update_status(
            node.id, NodeStatusUpdate(online=True, received_at=now, observed_at=now)
        )
    # El nodo-01 de la otra finca no cuenta para este.
    still = client.get(path, headers=nodes, params=params).json()
    assert still["steps"][0]["status"] == "waiting"
    other = client.get(path, headers=nodes, params={**params, "farm_id": "finca-dos"}).json()
    assert other["steps"][0]["status"] == "ok"
    assert client.get(path, headers=nodes, params={**params, "since": "ayer"}).status_code == 422
