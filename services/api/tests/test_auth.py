import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from avonitor_api import deps
from avonitor_api.config import ApiSettings, settings
from avonitor_api.deps import AdminUser, CurrentUser
from avonitor_api.login_throttle import MAX_FAILURES
from avonitor_api.routers import auth as auth_router
from avonitor_api.security import (
    InvalidTokenError,
    _b64encode,
    create_access_token,
    decode_access_token,
)
from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.models import User
from avonitor_core.domains.auth.schemas import AdminCreate, UserCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService

PASSWORD = "una frase larga de prueba"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/auth/me"
PASSWORD_CHANGE = "/api/v1/auth/password"
NEW_PASSWORD = "mi propia frase larga"


@pytest.fixture
def users(db, client):
    """Un admin y un farmer activos, un invitado sin contraseña, otro con la temporal y un
    usuario desactivado."""
    with db() as session:
        service = AuthService(session)
        admin = service.create_admin(
            AdminCreate(name="Ana", email="ana@finca.co", password=PASSWORD)
        )
        farmer_role = service._role("farmer").id
        rows = [
            User(
                role_id=farmer_role,
                name="Luis",
                email="luis@finca.co",
                status="active",
                password_hash=passwords.hash_password(PASSWORD),
            ),
            User(role_id=farmer_role, name="Eva", email="eva@finca.co"),
            User(role_id=farmer_role, name="Baja", email="baja@finca.co", status="disabled"),
        ]
        session.add_all(rows)
        session.commit()
        # Un agricultor nuevo necesita una finca (P-29).
        FarmService(session).create_farm(
            FarmCreate(
                mqtt_farm_id="finca-uts",
                name="Finca UTS",
                municipality="Piedecuesta, Santander",
                latitude=Decimal("7.0"),
                longitude=Decimal("-73.0"),
            )
        )
        temporary = service.create_user(
            UserCreate(
                name="Teo",
                email="teo@finca.co",
                role="farmer",
                password=PASSWORD,
                farm_ids=["finca-uts"],
            )
        )
        return {
            "admin": admin.id,
            "farmer": rows[0].id,
            "invited": rows[1].id,
            "disabled": rows[2].id,
            "temporary": temporary.id,
        }


def token_for(user_id: uuid.UUID, ttl=timedelta(hours=1), now=None, key=None) -> str:
    return create_access_token(user_id, key or settings.signing_key, ttl, now or datetime.now(UTC))


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_a_token_that_opens_me(client, users):
    response = client.post(LOGIN, json={"email": "Luis@Finca.co", "password": PASSWORD})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert (body["user"]["role"], body["user"]["email"]) == ("farmer", "luis@finca.co")
    me = client.get(ME, headers=bearer(body["access_token"]))
    assert me.status_code == 200 and me.json()["id"] == str(users["farmer"])


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("luis@finca.co", "otra contraseña"),
        ("nadie@finca.co", PASSWORD),
        ("eva@finca.co", PASSWORD),
    ],
)
def test_failed_login_says_the_same_for_every_cause(client, users, email, password):
    response = client.post(LOGIN, json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json() == {"detail": "Credenciales inválidas"}


def test_login_is_blocked_after_too_many_failures_for_that_email(client, users):
    for _ in range(MAX_FAILURES):
        wrong = client.post(LOGIN, json={"email": "luis@finca.co", "password": "otra"})
        assert wrong.status_code == 401
    blocked = client.post(LOGIN, json={"email": " LUIS@finca.co", "password": PASSWORD})
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0
    assert "Demasiados intentos" in blocked.json()["detail"]
    other = client.post(LOGIN, json={"email": "ana@finca.co", "password": PASSWORD})
    assert other.status_code == 200


def test_successful_login_clears_the_failures(client, users):
    for _ in range(2):
        for _ in range(MAX_FAILURES - 1):
            client.post(LOGIN, json={"email": "luis@finca.co", "password": "otra"})
        ok = client.post(LOGIN, json={"email": "luis@finca.co", "password": PASSWORD})
        assert ok.status_code == 200


def test_invalid_login_body_does_not_echo_the_password(client):
    response = client.post(LOGIN, json={"email": "a@b.co", "password": "x" * 200})
    assert response.status_code == 422
    assert "x" * 200 not in response.text


def test_token_lasts_the_configured_time(client, users):
    response = client.post(LOGIN, json={"email": "ana@finca.co", "password": PASSWORD})
    token = response.json()["access_token"]
    later = datetime.now(UTC) + settings.token_ttl + timedelta(seconds=1)
    assert client.get(ME, headers=bearer(token)).status_code == 200
    assert settings.token_ttl <= timedelta(hours=24)
    with pytest.raises(InvalidTokenError):
        decode_access_token(token, settings.signing_key, later)


def tampered(token: str) -> str:
    header, payload, signature = token.split(".")
    other = _b64encode(b'{"sub":"00000000-0000-0000-0000-000000000000","exp":9999999999}')
    return f"{header}.{other}.{signature}"


def unsigned(user_id: uuid.UUID) -> str:
    header = _b64encode(b'{"alg":"none","typ":"JWT"}')
    payload = _b64encode(f'{{"sub":"{user_id}","exp":9999999999}}'.encode())
    return f"{header}.{payload}."


@pytest.mark.parametrize(
    "make_headers",
    [
        lambda u: {},
        lambda u: bearer("no-es-un-token"),
        lambda u: bearer(tampered(token_for(u["farmer"]))),
        lambda u: bearer(unsigned(u["admin"])),
        lambda u: bearer(token_for(u["farmer"], key="otra-clave-" + "x" * 40)),
        lambda u: bearer(token_for(u["farmer"], now=datetime.now(UTC) - timedelta(hours=2))),
        lambda u: bearer(token_for(u["disabled"])),
        lambda u: bearer(token_for(uuid.uuid4())),
    ],
    ids=[
        "sin-token",
        "mal-formado",
        "alterado",
        "alg-none",
        "otra-clave",
        "vencido",
        "desactivado",
        "usuario-inexistente",
    ],
)
def test_me_rejects_tokens_that_do_not_serve(client, users, make_headers):
    response = client.get(ME, headers=make_headers(users))
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "Sesión inválida o vencida"}


EXAMPLE_KEY = "clave-falsa-solo-para-desarrollo"


def test_development_with_example_key_rejects_tokens_signed_with_it(client, users, monkeypatch):
    # Lo que queda al copiar `.env.example` tal cual: development y la clave publicada.
    copied = ApiSettings(_env_file=None, api_env="development", api_secret_key=EXAMPLE_KEY)
    monkeypatch.setattr(deps, "settings", copied)
    monkeypatch.setattr(auth_router, "settings", copied)

    forged = client.get(ME, headers=bearer(token_for(users["admin"], key=EXAMPLE_KEY)))
    assert forged.status_code == 401

    login = client.post(LOGIN, json={"email": "ana@finca.co", "password": PASSWORD})
    assert client.get(ME, headers=bearer(login.json()["access_token"])).status_code == 200


@pytest.fixture
def guarded(client):
    """App mínima con una ruta de admin y otra de cualquier usuario, sobre la misma base."""
    from avonitor_api.main import app

    probe = FastAPI(dependency_overrides_provider=app)
    probe.dependency_overrides = app.dependency_overrides

    @probe.get("/solo-admin")
    def admin_only(user: AdminUser) -> dict:
        return {"id": str(user.id)}

    @probe.get("/cualquiera")
    def anyone(user: CurrentUser) -> dict:
        return {"role": user.role}

    return TestClient(probe)


def test_admin_route_lets_admin_in_and_keeps_farmer_out(guarded, users):
    assert guarded.get("/solo-admin", headers=bearer(token_for(users["admin"]))).status_code == 200
    farmer = guarded.get("/solo-admin", headers=bearer(token_for(users["farmer"])))
    assert farmer.status_code == 403
    assert guarded.get("/solo-admin").status_code == 401


def test_any_user_route_lets_both_roles_in(guarded, users):
    for role in ("admin", "farmer"):
        response = guarded.get("/cualquiera", headers=bearer(token_for(users[role])))
        assert response.json() == {"role": role}


def test_temporary_password_only_opens_me_until_it_is_changed(client, guarded, users):
    response = client.post(LOGIN, json={"email": "teo@finca.co", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["password_change_required"] is True
    headers = bearer(response.json()["access_token"])
    assert client.get(ME, headers=headers).json()["status"] == "invited"
    blocked = guarded.get("/cualquiera", headers=headers)
    assert blocked.status_code == 403
    assert blocked.json() == {"detail": "Cambie la contraseña temporal antes de continuar"}

    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    changed = client.post(PASSWORD_CHANGE, headers=headers, json=body)
    assert changed.status_code == 200 and changed.json()["status"] == "active"
    assert guarded.get("/cualquiera", headers=headers).status_code == 200
    again = client.post(LOGIN, json={"email": "teo@finca.co", "password": NEW_PASSWORD})
    assert again.json()["password_change_required"] is False


def test_active_user_logs_in_without_a_required_change(client, users):
    response = client.post(LOGIN, json={"email": "luis@finca.co", "password": PASSWORD})
    assert response.json()["password_change_required"] is False


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"current_password": "otra contraseña", "new_password": NEW_PASSWORD}, 400),
        ({"current_password": PASSWORD, "new_password": PASSWORD}, 400),
        ({"current_password": PASSWORD, "new_password": "corta"}, 422),
    ],
)
def test_password_change_is_rejected_without_echoing_passwords(client, users, body, code):
    headers = bearer(token_for(users["temporary"]))
    response = client.post(PASSWORD_CHANGE, headers=headers, json=body)
    assert response.status_code == code
    assert all(value not in response.text for value in body.values())
    assert client.get(ME, headers=headers).json()["status"] == "invited"


def test_password_change_needs_a_session(client, users):
    body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    assert client.post(PASSWORD_CHANGE, json=body).status_code == 401


def test_password_change_is_blocked_after_too_many_failures(client, users):
    headers = bearer(token_for(users["temporary"]))
    wrong = {"current_password": "otra contraseña", "new_password": NEW_PASSWORD}
    for _ in range(MAX_FAILURES):
        assert client.post(PASSWORD_CHANGE, headers=headers, json=wrong).status_code == 400
    right = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    blocked = client.post(PASSWORD_CHANGE, headers=headers, json=right)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0
    assert client.get(ME, headers=headers).json()["status"] == "invited"
