"""Tablas del dominio weather: clima por finca y salud del proveedor (`modelo-datos.md` §5)."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base

RECORD_TYPES = ("observation", "forecast")
CHECK_STATUSES = ("ok", "error")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class WeatherRecord(Base):
    """Una hora de clima de una finca: ya ocurrida (`observation`) o pronosticada (`forecast`).

    Un pronóstico guarda cuándo se emitió y a cuántas horas: la inferencia y el
    reentrenamiento necesitan el que estaba vigente en su momento, no el último.
    """

    __tablename__ = "weather_records"
    __table_args__ = (
        CheckConstraint(_in("record_type", RECORD_TYPES), name="ck_weather_records_type"),
        CheckConstraint(
            "(record_type = 'forecast' AND forecast_issued_at IS NOT NULL"
            " AND forecast_horizon_h IS NOT NULL)"
            " OR (record_type = 'observation' AND forecast_issued_at IS NULL"
            " AND forecast_horizon_h IS NULL)",
            name="ck_weather_records_forecast_fields",
        ),
        CheckConstraint("air_humidity_pct BETWEEN 0 AND 100", name="ck_weather_records_hum"),
        CheckConstraint("precipitation_mm >= 0", name="ck_weather_records_rain"),
        CheckConstraint(
            "precipitation_probability_pct BETWEEN 0 AND 100", name="ck_weather_records_prob"
        ),
        CheckConstraint("wind_speed_ms >= 0", name="ck_weather_records_wind"),
        CheckConstraint("et0_mm >= 0", name="ck_weather_records_et0"),
        CheckConstraint("forecast_horizon_h >= 0", name="ck_weather_records_horizon"),
        Index("ix_weather_records_farm_observed", "farm_id", text("observed_at DESC")),
        Index(
            "ix_weather_records_farm_type_observed",
            "farm_id",
            "record_type",
            text("observed_at DESC"),
        ),
        # Dos índices parciales: `forecast_issued_at` es NULL en las observaciones y los NULL
        # no chocan en un UNIQUE. Así un sondeo repetido no duplica filas (§5).
        Index(
            "uq_weather_records_observation",
            "farm_id",
            "source",
            "observed_at",
            unique=True,
            postgresql_where=text("record_type = 'observation'"),
            sqlite_where=text("record_type = 'observation'"),
        ),
        Index(
            "uq_weather_records_forecast",
            "farm_id",
            "source",
            "forecast_issued_at",
            "observed_at",
            unique=True,
            postgresql_where=text("record_type = 'forecast'"),
            sqlite_where=text("record_type = 'forecast'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # FK a otro dominio por nombre de tabla (ver `avonitor_core/models.py`).
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    record_type: Mapped[str] = mapped_column(String(12))
    temperature_c: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    air_humidity_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    precipitation_mm: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    precipitation_probability_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    wind_speed_ms: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    # Evapotranspiración de referencia FAO-56 de la hora (mm). Open-Meteo la da con dos
    # decimales y no pasa de ~1 mm/h; NUMERIC(6,2) deja margen sin perder precisión.
    et0_mm: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    source: Mapped[str] = mapped_column(String(100))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    forecast_issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    forecast_horizon_h: Mapped[int | None] = mapped_column(Integer)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WeatherServiceCheck(Base):
    """Una consulta al proveedor y cómo le fue. Sistema › Servicio climático las resume."""

    __tablename__ = "weather_service_checks"
    __table_args__ = (
        CheckConstraint(_in("status", CHECK_STATUSES), name="ck_weather_service_checks_status"),
        CheckConstraint("latency_ms >= 0", name="ck_weather_service_checks_latency"),
        Index("ix_weather_service_checks_provider_checked", "provider", text("checked_at DESC")),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), Identity(always=True), primary_key=True
    )
    provider: Mapped[str] = mapped_column(String(80))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(8))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    detail: Mapped[str | None] = mapped_column(String(300))
