"""Fechas en UTC para lo que sale del core (`docs/api/README.md`: ISO 8601 en UTC)."""

from datetime import UTC, datetime


def as_utc(moment: datetime) -> datetime:
    """Devuelve la misma hora en UTC.

    PostgreSQL entrega la hora en la zona de la sesión, y SQLite (el de las pruebas) la
    entrega sin zona aunque se haya guardado en UTC. Una hora sin zona se toma como UTC.
    """
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)
