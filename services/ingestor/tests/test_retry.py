"""Un mensaje no se pierde si la base se cae: se reintenta el mismo hasta que vuelva."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker

from avonitor_core.domains.telemetry.models import TelemetryReading
from avonitor_ingestor.handler import MessageHandler
from avonitor_ingestor.retry import RETRY_MAX_WAIT_S, is_transient, keep_trying

TOPIC = "avonitor/v1/finca-uts/nodo-01/telemetry"
NOW = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
PAYLOAD = (
    b'{"schema": "telemetry.v2", "node_id": "nodo-01", "ts": "2026-10-01T14:30:00Z",'
    b' "seq": 1, "readings": {"soil_moisture_pct": 38.5}}'
)


class FakeSleep:
    """Anota las esperas en vez de esperar."""

    def __init__(self) -> None:
        self.waits: list[float] = []

    async def __call__(self, wait_s: float) -> None:
        self.waits.append(wait_s)


def connection_lost() -> OperationalError:
    return OperationalError("SELECT 1", {}, Exception("server closed the connection"))


def database_down_handler() -> MessageHandler:
    # Una ruta que no existe hace que SQLite falle al conectar, como una base caída.
    engine = create_engine("sqlite:////no/existe/avonitor.db")
    return MessageHandler(sessionmaker(bind=engine))


def test_database_down_is_raised_and_not_stored_as_rejected():
    with pytest.raises(OperationalError) as error:
        database_down_handler().handle(TOPIC, PAYLOAD, NOW)
    assert is_transient(error.value)


@pytest.mark.asyncio
async def test_same_message_is_stored_when_the_database_comes_back(session_factory):
    down, up = database_down_handler(), MessageHandler(session_factory)
    attempts: list[int] = []

    def save() -> str:
        attempts.append(1)
        handler = down if len(attempts) <= 3 else up
        return handler.handle(TOPIC, PAYLOAD, NOW)

    sleep = FakeSleep()
    assert await keep_trying(save, "la prueba", sleep) == "stored"
    assert sleep.waits == [1, 2, 4]
    with session_factory() as session:
        assert len(list(session.scalars(select(TelemetryReading)))) == 1


@pytest.mark.asyncio
async def test_wait_between_retries_has_a_ceiling():
    attempts: list[int] = []

    def save() -> str:
        attempts.append(1)
        if len(attempts) <= 10:
            raise connection_lost()
        return "stored"

    sleep = FakeSleep()
    assert await keep_trying(save, "la prueba", sleep) == "stored"
    assert max(sleep.waits) == RETRY_MAX_WAIT_S
    assert sleep.waits[-3:] == [RETRY_MAX_WAIT_S] * 3


@pytest.mark.asyncio
async def test_data_error_is_not_retried():
    def save() -> str:
        raise IntegrityError("INSERT", {}, Exception("check constraint"))

    sleep = FakeSleep()
    with pytest.raises(IntegrityError):
        await keep_trying(save, "la prueba", sleep)
    assert sleep.waits == []


@pytest.mark.parametrize(
    ("error", "transient"),
    [
        (connection_lost(), True),
        (DBAPIError("INSERT", {}, Exception("reset"), connection_invalidated=True), True),
        (DBAPIError("INSERT", {}, Exception("bad value")), False),
        (IntegrityError("INSERT", {}, Exception("check constraint")), False),
        (ValueError("no es de la base"), False),
    ],
)
def test_only_connection_errors_are_transient(error, transient):
    assert is_transient(error) is transient
