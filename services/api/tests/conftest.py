"""Las pruebas corren como desarrollo: sin esto, importar la app exigiría una clave real.

`client` usa una base SQLite en memoria en lugar de la de `DATABASE_URL`.
"""

import os
from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import avonitor_core.models  # noqa: F401  Registra todas las tablas.
from avonitor_core.db import Base, session_scope
from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.models import User
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.integrations import inference

# Antes de importar `avonitor_api`: sus ajustes se leen al importarlo.
os.environ.setdefault("API_ENV", "development")

# Contraseña de los usuarios de `world`; `login` la usa.
WORLD_PASSWORD = "una frase larga de prueba"


@pytest.fixture
def db() -> Iterator[sessionmaker[Session]]:
    # FastAPI corre las rutas síncronas en otro hilo; StaticPool comparte la única conexión.
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def client(db, monkeypatch) -> Iterator[TestClient]:
    from avonitor_api.login_throttle import LoginThrottle
    from avonitor_api.main import app
    from avonitor_api.routers import auth as auth_router

    # Cada prueba empieza sin fallos de inicio de sesión anotados por otra.
    monkeypatch.setattr(auth_router, "login_throttle", LoginThrottle())
    monkeypatch.setattr(auth_router, "password_throttle", LoginThrottle())
    # El costo real del hash no cambia ninguna regla y alarga cada prueba.
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)

    def test_session() -> Iterator[Session]:
        with db() as session:
            yield session

    app.dependency_overrides[session_scope] = test_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def world(db, client) -> None:
    """Dos fincas, un admin (`ana`) y un farmer (`luis`) que solo tiene `finca-uts`."""
    with db() as session:
        farms = FarmService(session)
        for mqtt_farm_id, name in (("finca-uts", "Finca UTS"), ("finca-dos", "Finca Dos")):
            farms.create_farm(
                FarmCreate(
                    mqtt_farm_id=mqtt_farm_id,
                    name=name,
                    municipality="Piedecuesta, Santander",
                    latitude=Decimal("7.081100"),
                    longitude=Decimal("-73.049800"),
                )
            )
        service = AuthService(session)
        service.create_admin(AdminCreate(name="Ana", email="ana@finca.co", password=WORLD_PASSWORD))
        farmer = User(
            role_id=service._role("farmer").id,
            name="Luis",
            email="luis@finca.co",
            status="active",
            password_hash=passwords.hash_password(WORLD_PASSWORD),
        )
        session.add(farmer)
        session.commit()
        service.assign_farm(farmer.id, "finca-uts")


@pytest.fixture
def technician(db, world) -> None:
    """`world` más un técnico de mantenimiento activo (`tec`), sin fincas asignadas."""
    with db() as session:
        service = AuthService(session)
        session.add(
            User(
                role_id=service._role("technician").id,
                name="Tec",
                email="tec@finca.co",
                status="active",
                password_hash=passwords.hash_password(WORLD_PASSWORD),
            )
        )
        session.commit()


@pytest.fixture
def login(client):
    """Inicia sesión por la API con la contraseña de `world` y devuelve la cabecera."""

    def headers_for(email: str) -> dict[str, str]:
        body = {"email": email, "password": WORLD_PASSWORD}
        response = client.post("/api/v1/auth/login", json=body)
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return headers_for


@pytest.fixture(autouse=True)
def no_quality_service(monkeypatch):
    """Ninguna prueba llama a una inferencia real para revisar la calidad de la lectura: sin
    esto, cada recomendación intentaría conectarse a `INFERENCE_URL`. Las pruebas del detector
    reemplazan `check_reading_quality` con lo que necesitan."""

    def unavailable(payload, client=None):
        raise inference.InferenceError("sin inferencia en las pruebas")

    monkeypatch.setattr(inference, "check_reading_quality", unavailable)
