"""Base de datos de prueba: SQLite en memoria con las FK activadas, una por prueba.

Las reglas de los servicios y las restricciones de las tablas (FK compuestas, CHECK,
UNIQUE) se prueban sin un PostgreSQL. Lo propio de PostgreSQL lo cubre la migración.
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

import avonitor_core.models  # noqa: F401  Registra todas las tablas en Base.metadata.
from avonitor_core.db import Base
from avonitor_core.integrations import inference


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record) -> None:
        # SQLite no revisa las FK si no se le pide en cada conexión.
        connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session
    engine.dispose()


@pytest.fixture(autouse=True)
def no_quality_service(monkeypatch):
    """Ninguna prueba llama a una inferencia real para revisar la calidad de la lectura: sin
    esto, cada recomendación intentaría conectarse a `INFERENCE_URL`. Las pruebas del detector
    reemplazan `check_reading_quality` con lo que necesitan."""

    def unavailable(payload, client=None):
        raise inference.InferenceError("sin inferencia en las pruebas")

    monkeypatch.setattr(inference, "check_reading_quality", unavailable)
