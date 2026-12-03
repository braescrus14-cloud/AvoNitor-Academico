import uuid

import pytest

from avonitor_core.domains.auth.models import User

USERS = "/api/v1/users"
TEMPORARY = "temporal-de-prueba-1"


def new_user(email: str = "eva@finca.co", role: str = "farmer") -> dict:
    farm_ids = ["finca-uts"] if role == "farmer" else []
    return {
        "name": "Eva",
        "email": email,
        "role": role,
        "password": TEMPORARY,
        "farm_ids": farm_ids,
    }


def user_id(client, headers, email: str) -> str:
    users = client.get(USERS, headers=headers).json()
    return next(user["id"] for user in users if user["email"] == email)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", USERS),
        ("post", USERS),
        ("delete", f"{USERS}/{'0' * 32}"),
        ("put", f"{USERS}/{'0' * 32}/farms"),
        ("patch", f"{USERS}/{'0' * 32}"),
    ],
)
def test_users_need_a_session_and_an_admin(client, technician, login, method, path):
    assert client.request(method, path).status_code == 401
    for who in ("luis@finca.co", "tec@finca.co"):
        response = client.request(method, path, headers=login(who), json=new_user())
        assert response.status_code == 403


def test_admin_lists_users_without_passwords(client, world, login):
    response = client.get(USERS, headers=login("ana@finca.co"))
    assert response.status_code == 200
    users = response.json()
    assert [(u["name"], u["role"], u["status"], u["farm_ids"]) for u in users] == [
        ("Ana", "admin", "active", []),
        ("Luis", "farmer", "active", ["finca-uts"]),
    ]
    assert all("password" not in key for user in users for key in user)


def test_admin_creates_an_invited_user_and_cannot_repeat_the_email(client, world, login):
    headers = login("ana@finca.co")
    response = client.post(USERS, headers=headers, json=new_user(" Eva@Finca.co "))
    assert response.status_code == 201
    created = response.json()
    assert (created["email"], created["status"]) == ("eva@finca.co", "invited")
    assert created["farm_ids"] == ["finca-uts"]
    assert TEMPORARY not in response.text
    assert client.post(USERS, headers=headers, json=new_user()).status_code == 409


def test_new_farmer_gets_its_farms_and_sees_only_them(client, world, login, db):
    # P-29: antes el agricultor creado desde la web no veía ninguna finca.
    body = {**new_user(), "farm_ids": ["finca-dos"]}
    assert client.post(USERS, headers=login("ana@finca.co"), json=body).status_code == 201
    with db() as session:
        session.query(User).filter_by(email="eva@finca.co").update({"status": "active"})
        session.commit()
    body = {"email": "eva@finca.co", "password": TEMPORARY}
    token = client.post("/api/v1/auth/login", json=body).json()["access_token"]
    farms = client.get("/api/v1/farms", headers={"Authorization": f"Bearer {token}"}).json()
    assert [farm["id"] for farm in farms] == ["finca-dos"]


@pytest.mark.parametrize(
    ("farm_ids", "role", "code"),
    [
        ([], "farmer", 422),
        (["finca-uts"], "admin", 422),
        (["finca-uts"], "technician", 422),
        (["no-existe"], "farmer", 400),
    ],
)
def test_farms_must_match_the_role_and_exist(client, world, login, farm_ids, role, code):
    body = {**new_user(role=role), "farm_ids": farm_ids}
    headers = login("ana@finca.co")
    assert client.post(USERS, headers=headers, json=body).status_code == code
    assert "eva@finca.co" not in client.get(USERS, headers=headers).text


def test_admin_changes_the_farms_of_a_farmer_and_it_sees_them_at_once(client, world, login):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    luis = user_id(client, admin, "luis@finca.co")
    response = client.put(f"{USERS}/{luis}/farms", headers=admin, json={"farm_ids": ["finca-dos"]})
    assert response.status_code == 200
    assert response.json()["farm_ids"] == ["finca-dos"]
    farms = client.get("/api/v1/farms", headers=farmer).json()
    assert [farm["id"] for farm in farms] == ["finca-dos"]
    lost = client.get("/api/v1/devices", headers=farmer, params={"farm_id": "finca-uts"})
    assert lost.status_code == 404


@pytest.mark.parametrize(
    ("who", "farm_ids", "code"),
    [
        ("luis@finca.co", [], 422),
        ("luis@finca.co", ["no-existe"], 400),
        ("ana@finca.co", ["finca-uts"], 409),
        (None, ["finca-uts"], 404),
    ],
)
def test_farms_change_is_refused_without_touching_them(client, world, login, who, farm_ids, code):
    admin = login("ana@finca.co")
    target = user_id(client, admin, who) if who else str(uuid.UUID(int=0))
    response = client.put(f"{USERS}/{target}/farms", headers=admin, json={"farm_ids": farm_ids})
    assert response.status_code == code
    if code == 422:
        assert response.json()["detail"][0]["msg"] == "Fincas: no puede estar vacío"
    farms = {user["email"]: user["farm_ids"] for user in client.get(USERS, headers=admin).json()}
    assert farms == {"ana@finca.co": [], "luis@finca.co": ["finca-uts"]}


def test_short_temporary_password_is_rejected_without_echoing_it(client, world, login):
    body = {**new_user(), "password": "corta"}
    response = client.post(USERS, headers=login("ana@finca.co"), json=body)
    assert response.status_code == 422
    assert "corta" not in response.text
    # El formulario muestra `msg` tal cual: en español y con el campo delante.
    assert [error["msg"] for error in response.json()["detail"]] == [
        "Contraseña: debe tener al menos 8 caracteres"
    ]


def test_invalid_email_and_role_are_explained_in_spanish(client, world, login):
    body = {**new_user(), "email": "eva-sin-arroba", "role": "jefe"}
    response = client.post(USERS, headers=login("ana@finca.co"), json=body)
    assert response.status_code == 422
    assert sorted(error["msg"] for error in response.json()["detail"]) == [
        "Correo: no es un correo válido",
        "Rol: debe ser 'farmer', 'admin' o 'technician'",
    ]


def test_removed_user_disappears_and_its_session_stops_working(client, world, login, db):
    admin, farmer = login("ana@finca.co"), login("luis@finca.co")
    luis = user_id(client, admin, "luis@finca.co")
    assert client.delete(f"{USERS}/{luis}", headers=admin).status_code == 204
    with db() as session:
        assert session.get(User, uuid.UUID(luis)) is None
    assert client.get("/api/v1/auth/me", headers=farmer).status_code == 401
    assert client.delete(f"{USERS}/{luis}", headers=admin).status_code == 404


def test_the_only_active_admin_cannot_be_removed(client, world, login):
    admin = login("ana@finca.co")
    ana = user_id(client, admin, "ana@finca.co")
    response = client.delete(f"{USERS}/{ana}", headers=admin)
    assert response.status_code == 409
    assert client.get("/api/v1/auth/me", headers=admin).status_code == 200


def test_admin_edits_a_user_and_the_change_is_listed(client, world, login):
    headers = login("ana@finca.co")
    luis = user_id(client, headers, "luis@finca.co")
    body = {"name": "Persona editada", "email": "Editada@Finca.co"}
    response = client.patch(f"{USERS}/{luis}", headers=headers, json=body)
    assert response.status_code == 200
    edited = response.json()
    assert (edited["name"], edited["email"], edited["farm_ids"]) == (
        "Persona editada",
        "editada@finca.co",
        ["finca-uts"],
    )
    assert user_id(client, headers, "editada@finca.co") == luis


def test_admin_creates_a_technician_who_sees_every_farm(client, world, login):
    headers = login("ana@finca.co")
    response = client.post(USERS, headers=headers, json=new_user(role="technician"))
    assert response.status_code == 201
    created = response.json()
    assert (created["role"], created["status"], created["farm_ids"]) == (
        "technician",
        "invited",
        [],
    )
    farms = client.put(
        f"{USERS}/{created['id']}/farms", headers=headers, json={"farm_ids": ["finca-uts"]}
    )
    assert farms.status_code == 409
    assert "técnico" in farms.json()["detail"]


def test_a_farmer_becomes_a_technician_and_back(client, world, login):
    headers = login("ana@finca.co")
    luis = user_id(client, headers, "luis@finca.co")
    response = client.patch(f"{USERS}/{luis}", headers=headers, json={"role": "technician"})
    assert (response.status_code, response.json()["farm_ids"]) == (200, [])
    farms = client.get("/api/v1/farms", headers=login("luis@finca.co")).json()
    assert {farm["id"] for farm in farms} == {"finca-uts", "finca-dos"}
    back = client.patch(f"{USERS}/{luis}", headers=headers, json={"role": "farmer"})
    assert back.status_code == 400
    body = {"role": "farmer", "farm_ids": ["finca-dos"]}
    back = client.patch(f"{USERS}/{luis}", headers=headers, json=body)
    assert (back.status_code, back.json()["farm_ids"]) == (200, ["finca-dos"])


def test_promoting_to_admin_drops_the_farms(client, world, login):
    headers = login("ana@finca.co")
    luis = user_id(client, headers, "luis@finca.co")
    response = client.patch(f"{USERS}/{luis}", headers=headers, json={"role": "admin"})
    assert (response.status_code, response.json()["farm_ids"]) == (200, [])


@pytest.mark.parametrize(
    ("who", "body", "code"),
    [
        ("luis@finca.co", {}, 422),
        ("luis@finca.co", {"email": "ana@finca.co"}, 409),
        ("luis@finca.co", {"farm_ids": ["no-existe"]}, 400),
        ("ana@finca.co", {"role": "farmer", "farm_ids": ["finca-uts"]}, 409),
        ("ana@finca.co", {"role": "technician"}, 409),
        ("ana@finca.co", {"farm_ids": ["finca-uts"]}, 409),
        ("luis@finca.co", {"password": "otra-clave-larga"}, 422),
    ],
    ids=[
        "nada",
        "correo-ajeno",
        "finca-desconocida",
        "ultimo-admin",
        "ultimo-admin-a-tecnico",
        "admin-con-fincas",
        "clave",
    ],
)
def test_an_edit_is_refused_without_touching_the_user(client, world, login, who, body, code):
    headers = login("ana@finca.co")
    target = user_id(client, headers, who)
    before = client.get(USERS, headers=headers).json()
    assert client.patch(f"{USERS}/{target}", headers=headers, json=body).status_code == code
    assert client.get(USERS, headers=headers).json() == before


def test_an_unknown_user_cannot_be_edited(client, world, login):
    response = client.patch(
        f"{USERS}/{uuid.UUID(int=0)}", headers=login("ana@finca.co"), json={"name": "X"}
    )
    assert response.status_code == 404
