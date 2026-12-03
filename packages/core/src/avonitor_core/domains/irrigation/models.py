"""Tablas del dominio irrigation: modelos, recomendaciones, ajustes, órdenes de riego y los
riegos hechos a mano fuera del sistema.

Siguen `modelo-datos.md` §5 («Dominio `irrigation`»). Las FK hacia `nodes` y `users` se
declaran por nombre de tabla: irrigation no importa los models de devices ni de auth
(`AGENTS.md`). `avonitor_core.models` registra todas las tablas juntas.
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
    Text,
    UniqueConstraint,
    Uuid,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base

TRIGGERS = ("manual", "automatic")
ACTIONS = ("start", "stop")
ORIGINS = ("manual", "automatic", "schedule")
END_REASONS = (
    "completed",
    "stopped_by_user",
    "safety_timeout",
    "invalid_readings",
    "rain",
    "node_offline",
    "rejected",
    "expired",
    "failed",
)
WATER_VOLUME_SOURCES = ("measured", "estimated", "simulated")
# Lo que el nodo responde en el ack (`irrigation-command.v1`). `pending` no está: es la orden
# sin ningún evento todavía (ADR 0008).
ACK_STATUSES = ("accepted", "rejected", "completed")
# [PROVISIONAL] Rangos de un riego a mano (manguera o regadera). Más de 4 h o de 1000 L para
# una planta es casi seguro un error de digitación; los mismos límites valida el schema.
HAND_WATERING_MAX_DURATION_MIN = 240
HAND_WATERING_MAX_WATER_L = 1000

_JSON = JSON().with_variant(JSONB, "postgresql")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class AiModel(Base):
    """Versión inmutable de un modelo exportado por `ml/` (`metadata.json`).

    `threshold` es el umbral de probabilidad con el que la versión decide regar: lo elige ML
    al exportar y cambia con cada entrenamiento, así que va con la versión y no en
    configuración.
    """

    __tablename__ = "ai_models"
    __table_args__ = (
        UniqueConstraint("name", "version", name="uq_ai_models_name_version"),
        CheckConstraint("threshold BETWEEN 0 AND 1", name="ck_ai_models_threshold"),
        # Un solo modelo vigente por tarea (`name`); otras tareas (plagas) tendrán el suyo.
        Index(
            "uq_ai_models_active_name",
            "name",
            unique=True,
            postgresql_where=text("is_active"),
            sqlite_where=text("is_active"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(60))
    algorithm: Mapped[str] = mapped_column(String(100))
    trained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    features: Mapped[list[str]] = mapped_column(_JSON)
    metrics: Mapped[dict[str, Any] | None] = mapped_column(_JSON)
    threshold: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Recommendation(Base):
    """Una ejecución del análisis de riego de un nodo y su salida binaria.

    `model_id` es NULL cuando el core no pudo consultar el modelo (inferencia caída, sin
    modelo activo o sin datos): entonces no se recomienda regar y `reason` dice por qué
    (criterio de la tarjeta «Inferencia del modelo y recomendación de riego»).
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        # Destino de la FK compuesta de irrigation_commands: la orden y su recomendación son
        # del mismo nodo.
        UniqueConstraint("id", "node_id", name="uq_recommendations_id_node_id"),
        CheckConstraint(_in("trigger", TRIGGERS), name="ck_recommendations_trigger"),
        CheckConstraint("probability BETWEEN 0 AND 1", name="ck_recommendations_probability"),
        CheckConstraint(
            "(model_id IS NULL) = (probability IS NULL)",
            name="ck_recommendations_probability_with_model",
        ),
        CheckConstraint(
            "model_id IS NOT NULL OR (NOT irrigation_recommended AND reason IS NOT NULL)",
            name="ck_recommendations_no_model_no_irrigation",
        ),
        Index("ix_recommendations_node_created", "node_id", text("created_at DESC")),
        Index("ix_recommendations_model_created", "model_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # FK a otro dominio por nombre de tabla (ver `avonitor_core/models.py`).
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    model_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("ai_models.id"))
    irrigation_recommended: Mapped[bool] = mapped_column(Boolean)
    probability: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    # Vector completo de features que vio el modelo, con su nombre, no solo las seis del FDC.
    inputs: Mapped[dict[str, Any]] = mapped_column(_JSON)
    trigger: Mapped[str] = mapped_column(String(12))
    reason: Mapped[str | None] = mapped_column(Text)
    # Revisión de calidad de la lectura con la misma serie (ADR 0013): `{model_version,
    # findings}`. NULL si la inferencia no respondió o si es anterior al detector.
    quality: Mapped[dict[str, Any] | None] = mapped_column(_JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IrrigationNodeSettings(Base):
    """Ajustes de riego de un nodo (RF-15, RF-20). Sin fila, valen los de `server_default`."""

    __tablename__ = "irrigation_node_settings"
    __table_args__ = (
        CheckConstraint(
            "max_duration_s BETWEEN 60 AND 3600", name="ck_irrigation_node_settings_max_duration"
        ),
        CheckConstraint(
            "soil_moisture_trigger_pct BETWEEN 5 AND 95",
            name="ck_irrigation_node_settings_soil_trigger",
        ),
        CheckConstraint(
            "read_interval_s BETWEEN 10 AND 3600", name="ck_irrigation_node_settings_read_interval"
        ),
        CheckConstraint(
            "nominal_flow_lpm > 0 AND nominal_flow_lpm <= 200",
            name="ck_irrigation_node_settings_flow",
        ),
        Index("ix_irrigation_node_settings_updated_by", "updated_by"),
    )

    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), primary_key=True)
    automatic_mode: Mapped[bool] = mapped_column(Boolean, server_default=false())
    max_duration_s: Mapped[int] = mapped_column(Integer, server_default=text("3600"))
    soil_moisture_trigger_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), server_default=text("45.00")
    )
    read_interval_s: Mapped[int] = mapped_column(Integer, server_default=text("60"))
    nominal_flow_lpm: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    # RESTRICT y no SET NULL: se conserva quién hizo el ajuste (`modelo-datos.md`).
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class IrrigationCommand(Base):
    """Orden de riego (`irrigation-command.v1`) y cómo terminó.

    Está `pending` mientras no tiene eventos; el ingestor la envía y registra los acks.
    """

    __tablename__ = "irrigation_commands"
    __table_args__ = (
        ForeignKeyConstraint(
            ["recommendation_id", "node_id"],
            ["recommendations.id", "recommendations.node_id"],
            name="fk_irrigation_commands_recommendation_node",
        ),
        CheckConstraint(_in("action", ACTIONS), name="ck_irrigation_commands_action"),
        CheckConstraint(_in("origin", ORIGINS), name="ck_irrigation_commands_origin"),
        # Nunca un `start` sin duración: el nodo corta el relé al cumplirla (tarjeta 14).
        # El riego manual empieza en 60 s (DEC-003); el contrato admite desde 1 s.
        CheckConstraint(
            "action <> 'start' OR (duration_s IS NOT NULL AND ("
            "(origin = 'manual' AND duration_s BETWEEN 60 AND 3600)"
            " OR (origin <> 'manual' AND duration_s BETWEEN 1 AND 3600)))",
            name="ck_irrigation_commands_start_duration",
        ),
        CheckConstraint(
            "(origin = 'manual' AND requested_by IS NOT NULL)"
            " OR (origin IN ('automatic', 'schedule') AND requested_by IS NULL)",
            name="ck_irrigation_commands_requested_by",
        ),
        CheckConstraint("finished_at >= issued_at", name="ck_irrigation_commands_finished_at"),
        CheckConstraint("sent_at >= issued_at", name="ck_irrigation_commands_sent_at"),
        CheckConstraint(_in("end_reason", END_REASONS), name="ck_irrigation_commands_end_reason"),
        CheckConstraint(
            "action = 'start' OR (finished_at IS NULL AND end_reason IS NULL)",
            name="ck_irrigation_commands_end_only_start",
        ),
        CheckConstraint(
            "(finished_at IS NULL) = (end_reason IS NULL)", name="ck_irrigation_commands_end"
        ),
        CheckConstraint("water_volume_l >= 0", name="ck_irrigation_commands_water_volume"),
        CheckConstraint(
            _in("water_volume_source", WATER_VOLUME_SOURCES),
            name="ck_irrigation_commands_water_source",
        ),
        CheckConstraint(
            "(water_volume_l IS NULL) = (water_volume_source IS NULL)",
            name="ck_irrigation_commands_water_together",
        ),
        Index("ix_irrigation_commands_node_issued", "node_id", text("issued_at DESC")),
        # La cola del ingestor: órdenes sin enviar, que son pocas frente al historial.
        Index(
            "ix_irrigation_commands_unsent",
            "issued_at",
            postgresql_where=text("sent_at IS NULL"),
            sqlite_where=text("sent_at IS NULL"),
        ),
        Index("ix_irrigation_commands_requested_by", "requested_by"),
        Index(
            "ix_irrigation_commands_recommendation_id",
            "recommendation_id",
            postgresql_where=text("recommendation_id IS NOT NULL"),
            sqlite_where=text("recommendation_id IS NOT NULL"),
        ),
    )

    command_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    recommendation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    action: Mapped[str] = mapped_column(String(10))
    duration_s: Mapped[int | None] = mapped_column(Integer)
    origin: Mapped[str] = mapped_column(String(12))
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Cuándo la tomó el ingestor para publicarla (ADR 0008). NULL: todavía no se envió. Sin
    # esta marca cada vuelta la reenviaría, y el nodo rechaza un segundo `start` (busy).
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(String(20))
    water_volume_l: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    water_volume_source: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IrrigationCommandEvent(Base):
    """Un ack del nodo para una orden (`accepted`, `rejected` o `completed`)."""

    __tablename__ = "irrigation_command_events"
    __table_args__ = (
        CheckConstraint(_in("status", ACK_STATUSES), name="ck_irrigation_command_events_status"),
        Index(
            "ix_irrigation_command_events_command_received", "command_id", text("received_at DESC")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    command_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("irrigation_commands.command_id"))
    status: Mapped[str] = mapped_column(String(12))
    detail: Mapped[str | None] = mapped_column(String(200))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class HandWatering(Base):
    """Un riego hecho a mano cerca de un nodo, sin pasar por la válvula del sistema.

    Lo anota una persona para que la subida del suelo no parezca una falla de la sonda: cuenta
    como riego en la serie horaria del nodo (`history.hand_watering_interval`). La FK compuesta
    obliga a que el nodo sea de la finca. `recorded_by` no se borra mientras cite al usuario
    (`ON DELETE RESTRICT`), como en `manual_readings` (P-27).
    """

    __tablename__ = "hand_waterings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["node_id", "farm_id"],
            ["nodes.id", "nodes.farm_id"],
            name="fk_hand_waterings_node_farm",
        ),
        CheckConstraint(
            f"duration_min BETWEEN 1 AND {HAND_WATERING_MAX_DURATION_MIN}",
            name="ck_hand_waterings_duration",
        ),
        CheckConstraint(
            f"water_l > 0 AND water_l <= {HAND_WATERING_MAX_WATER_L}",
            name="ck_hand_waterings_water",
        ),
        Index("ix_hand_waterings_node_watered", "node_id", "watered_at"),
        Index("ix_hand_waterings_farm_watered", "farm_id", "watered_at"),
        Index("ix_hand_waterings_recorded_by", "recorded_by"),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), Identity(always=True), primary_key=True
    )
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    node_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    watered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_min: Mapped[int | None] = mapped_column(SmallInteger)
    water_l: Mapped[Decimal | None] = mapped_column(Numeric(6, 1))
    notes: Mapped[str | None] = mapped_column(String(200))
    recorded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
