"""Tablas del dominio telemetry: lecturas válidas, descartadas y manuales (`modelo-datos.md` §5).

Las FK hacia `farms`, `plots`, `nodes` y `users` se declaran por nombre de tabla: telemetry no
importa los models de otros dominios (`AGENTS.md`).
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base

REJECTION_REASONS = (
    "invalid_json",
    "schema_mismatch",
    "out_of_range",
    "unknown_node",
    "node_mismatch",
)
# Variables que se anotan a mano: hoy solo el pH del suelo, que el nodo no mide.
MANUAL_VARIABLES = ("soil_ph",)


class TelemetryReading(Base):
    """Un mensaje `telemetry.v2` validado. NULL es «no se midió», no cero."""

    __tablename__ = "telemetry_readings"
    __table_args__ = (
        # Un reenvío de QoS 1 repite ts y seq. Con NULLS NOT DISTINCT, un seq vacío también
        # cuenta como igual (`modelo-datos.md` §9.5). El servicio lo revisa antes de guardar.
        # Su índice empieza por (node_id, observed_at) y sirve también a las últimas lecturas.
        UniqueConstraint(
            "node_id",
            "observed_at",
            "seq",
            name="uq_telemetry_readings_message",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("seq >= 0", name="ck_telemetry_readings_seq"),
        CheckConstraint("soil_moisture_pct BETWEEN 0 AND 100", name="ck_telemetry_readings_soil"),
        CheckConstraint("soil_adc_raw BETWEEN 0 AND 4095", name="ck_telemetry_readings_adc"),
        CheckConstraint("air_temperature_c BETWEEN -20 AND 60", name="ck_telemetry_readings_temp"),
        CheckConstraint("air_humidity_pct BETWEEN 0 AND 100", name="ck_telemetry_readings_hum"),
        CheckConstraint("battery_v >= 0", name="ck_telemetry_readings_battery"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), Identity(always=True), primary_key=True
    )
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    seq: Mapped[int | None] = mapped_column(BigInteger)
    soil_moisture_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    soil_adc_raw: Mapped[int | None] = mapped_column(SmallInteger)
    air_temperature_c: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    air_humidity_pct: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    light_detected: Mapped[bool | None] = mapped_column(Boolean)
    sensors: Mapped[dict[str, Any] | None] = mapped_column(JSON().with_variant(JSONB, "postgresql"))
    battery_v: Mapped[Decimal | None] = mapped_column(Numeric(6, 3))
    rssi_dbm: Mapped[int | None] = mapped_column(Integer)
    schema_version: Mapped[str] = mapped_column(String(30))


class RejectedReading(Base):
    """Mensaje descartado y por qué (RF-21). Guarda el error, no el mensaje."""

    __tablename__ = "rejected_readings"
    __table_args__ = (
        CheckConstraint(
            f"reason IN ({', '.join(repr(r) for r in REJECTION_REASONS)})",
            name="ck_rejected_readings_reason",
        ),
        Index("ix_rejected_readings_node_id_received_at", "node_id", "received_at"),
        Index(
            "ix_rejected_readings_topic_received_at", "mqtt_farm_id", "mqtt_node_id", "received_at"
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), Identity(always=True), primary_key=True
    )
    node_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("nodes.id"))
    mqtt_farm_id: Mapped[str] = mapped_column(String(40))
    mqtt_node_id: Mapped[str] = mapped_column(String(40))
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str] = mapped_column(String(20))
    field: Mapped[str | None] = mapped_column(String(80))
    detail: Mapped[str | None] = mapped_column(String(300))
    schema_version: Mapped[str | None] = mapped_column(String(30))


class ManualReading(Base):
    """Una lectura anotada a mano por una persona; hoy solo el pH del suelo.

    `node_id` es el nodo cercano a la muestra. Las FK compuestas obligan a que el nodo y el
    lote sean de la misma finca. `recorded_by` no se puede borrar mientras cite al usuario
    (`ON DELETE RESTRICT`): así el borrado de un usuario con lecturas lo desactiva (P-27).
    """

    __tablename__ = "manual_readings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["node_id", "farm_id"],
            ["nodes.id", "nodes.farm_id"],
            name="fk_manual_readings_node_farm",
        ),
        ForeignKeyConstraint(
            ["plot_id", "farm_id"],
            ["plots.id", "plots.farm_id"],
            name="fk_manual_readings_plot_farm",
        ),
        CheckConstraint(
            f"variable IN ({', '.join(repr(v) for v in MANUAL_VARIABLES)})",
            name="ck_manual_readings_variable",
        ),
        CheckConstraint("value BETWEEN 0 AND 14", name="ck_manual_readings_value"),
        Index("ix_manual_readings_farm_variable_measured", "farm_id", "variable", "measured_at"),
        Index(
            "ix_manual_readings_node_measured",
            "node_id",
            "measured_at",
            postgresql_where=text("node_id IS NOT NULL"),
            sqlite_where=text("node_id IS NOT NULL"),
        ),
        Index("ix_manual_readings_recorded_by", "recorded_by"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), Identity(always=True), primary_key=True
    )
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    plot_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    node_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    variable: Mapped[str] = mapped_column(String(20), server_default="soil_ph")
    value: Mapped[Decimal] = mapped_column(Numeric(4, 2))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    notes: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# De dónde salió la calibración de un nodo (ADR 0015). Sin fila, el nodo usa la de fábrica.
CALIBRATION_SOURCES = ("auto", "manual")


class SoilCalibration(Base):
    """La calibración de la sonda del suelo de un nodo: ADC seco y mojado (ADR 0015).

    Con ella el core calcula `soil_moisture_pct` desde `soil_adc_raw`. `source` dice si la
    ajustó el sistema (`auto`) o una persona (`manual`); una `manual` no se toca sola.
    `updated_by` es quien la cambió a mano (NULL si la ajustó el sistema). `learn_from` es
    desde cuándo aprende el ajuste automático: al volver a él se ignora lo anterior, para no
    reaprender un valor malo.
    """

    __tablename__ = "soil_calibrations"
    __table_args__ = (
        CheckConstraint(
            f"source IN ({', '.join(repr(s) for s in CALIBRATION_SOURCES)})",
            name="ck_soil_calibrations_source",
        ),
        # `calibration.MIN_SPAN_ADC`: seco y mojado separados por lo menos 500 de ADC.
        CheckConstraint(
            "wet_adc >= 0 AND dry_adc <= 4095 AND dry_adc - wet_adc >= 500",
            name="ck_soil_calibrations_range",
        ),
        Index("ix_soil_calibrations_updated_by", "updated_by"),
    )

    node_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("nodes.id", ondelete="CASCADE"), primary_key=True
    )
    dry_adc: Mapped[int] = mapped_column(SmallInteger)
    wet_adc: Mapped[int] = mapped_column(SmallInteger)
    source: Mapped[str] = mapped_column(String(10))
    learn_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
