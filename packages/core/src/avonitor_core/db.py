from collections.abc import Iterator
from datetime import datetime

from sqlalchemy import DateTime, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from avonitor_core.config import settings

# Valores que caben en las columnas enteras de PostgreSQL. Un dato de afuera que los pase
# daría `DataError` al guardar, así que los esquemas lo rechazan antes.
INTEGER_MIN, INTEGER_MAX = -(2**31), 2**31 - 1
BIGINT_MAX = 2**63 - 1

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base de todas las tablas. Alembic la usa para autogenerar migraciones."""


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def session_scope() -> Iterator[Session]:
    """Una sesión por unidad de trabajo (petición HTTP, mensaje MQTT, tarea)."""
    with SessionLocal() as session:
        yield session
