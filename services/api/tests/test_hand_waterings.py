import pytest

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.models import User
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import PlotCreate
from avonitor_core.domains.farms.service import FarmService

HAND = "/api/v1/irrigation/hand-waterings"
MARTA_PASSWORD = "otra frase larga de prueba"


@pytest.fixture
def farms_with_nodes(db, world):
    """`nodo-01` en `finca-uts` y `nodo-09` en `finca-dos`; `marta` es otra farmer de
    `finca-uts`."""
    with db() as session:
        farms, devices = FarmService(session), DeviceService(session)
        for farm_id, node_id in (("finca-uts", "nodo-01"), ("finca-dos", "nodo-09")):
            farm = farms.get_farm(farm_id)
            plot = farms.add_plot(farm_id, PlotCreate(name="Lote"))
            devices.register_node(
                NodeCreate(farm_id=farm.id, plot_id=plot.id, mqtt_node_id=node_id, name=node_id)
            )
        auth = AuthService(session)
        marta = User(
            role_id=auth._role("farmer").id,
            name="Marta",
            email="marta@finca.co",
            status="active",
            password_hash=passwords.hash_password(MARTA_PASSWORD),
        )
        session.add(marta)
        session.commit()
        auth.assign_farm(marta.id, "finca-uts")


@pytest.fixture
def marta(client, farms_with_nodes) -> dict[str, str]:
    """Cabecera de sesión de `marta`, que no usa la contraseña de `world`."""
    credentials = {"email": "marta@finca.co", "password": MARTA_PASSWORD}
    token = client.post("/api/v1/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def body(**values) -> dict:
    return {
        "node_id": "nodo-01",
        "watered_at": "2026-11-25T12:30:00Z",
        "duration_min": 15,
        "water_l": 40,
        "notes": "Con manguera",
    } | values


def test_hand_waterings_need_a_session(client, farms_with_nodes):
    assert client.get(HAND).status_code == 401
    assert client.post(HAND, json=body()).status_code == 401
    assert client.delete(f"{HAND}/1").status_code == 401


def test_farmer_records_and_lists_hand_waterings_of_own_node(
    client, farms_with_nodes, login, marta
):
    headers = login("luis@finca.co")
    created = client.post(HAND, json=body(), headers=headers)
    assert created.status_code == 201, created.text
    assert created.json() | {"id": 0} == {
        "id": 0,
        "node_id": "nodo-01",
        "watered_at": "2026-11-25T12:30:00Z",
        "duration_min": 15,
        "water_l": 40.0,
        "notes": "Con manguera",
        "created_by": "Luis",
        "is_mine": True,
    }
    later = body(watered_at="2026-11-25T13:00:00Z", duration_min=None, water_l=None, notes="")
    assert client.post(HAND, json=later, headers=headers).status_code == 201
    listed = client.get(HAND, params={"node_id": "nodo-01"}, headers=headers).json()
    assert [(w["watered_at"], w["notes"]) for w in listed] == [
        ("2026-11-25T13:00:00Z", None),
        ("2026-11-25T12:30:00Z", "Con manguera"),
    ]
    in_range = {"from": "2026-11-25T12:00:00Z", "to": "2026-11-25T12:45:00Z"}
    assert len(client.get(HAND, params=in_range, headers=headers).json()) == 1
    inverted = {"from": "2026-11-25T13:00:00Z", "to": "2026-11-25T12:00:00Z"}
    assert client.get(HAND, params=inverted, headers=headers).status_code == 400
    seen_by_marta = client.get(HAND, headers=marta).json()
    assert [(w["created_by"], w["is_mine"]) for w in seen_by_marta] == [("Luis", False)] * 2


def test_another_farm_is_not_revealed(client, farms_with_nodes, login):
    admin = login("ana@finca.co")
    other = client.post(HAND, json=body(node_id="nodo-09"), headers=admin)
    assert other.status_code == 201
    farmer = login("luis@finca.co")
    assert client.post(HAND, json=body(node_id="nodo-09"), headers=farmer).status_code == 404
    assert client.get(HAND, headers=farmer).json() == []
    assert client.get(HAND, params={"node_id": "nodo-09"}, headers=farmer).status_code == 404
    assert client.get(HAND, params={"farm_id": "finca-dos"}, headers=farmer).status_code == 404
    assert client.delete(f"{HAND}/{other.json()['id']}", headers=farmer).status_code == 404
    assert client.delete(f"{HAND}/999", headers=farmer).status_code == 404
    assert len(client.get(HAND, params={"farm_id": "finca-dos"}, headers=admin).json()) == 1


def test_only_the_author_or_an_admin_deletes_a_hand_watering(
    client, farms_with_nodes, login, marta
):
    luis, admin = login("luis@finca.co"), login("ana@finca.co")
    first = client.post(HAND, json=body(), headers=luis).json()["id"]
    second = client.post(HAND, json=body(), headers=luis).json()["id"]
    assert client.delete(f"{HAND}/{first}", headers=marta).status_code == 403
    assert client.delete(f"{HAND}/{first}", headers=luis).status_code == 204
    assert client.delete(f"{HAND}/{second}", headers=admin).status_code == 204
    assert client.get(HAND, headers=luis).json() == []


@pytest.mark.parametrize(
    "values",
    [
        {"watered_at": "2999-01-01T00:00:00Z"},
        {"duration_min": 0},
        {"duration_min": 241},
        {"water_l": 0},
        {"water_l": 1001},
        {"notes": "x" * 201},
        {"farm_id": "finca-uts"},
    ],
)
def test_invalid_hand_waterings_are_refused(client, farms_with_nodes, login, values):
    response = client.post(HAND, json=body(**values), headers=login("luis@finca.co"))
    assert response.status_code == 422
