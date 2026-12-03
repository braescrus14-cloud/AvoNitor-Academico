"""Tablas del dominio alerts (`modelo-datos.md` §5, «Dominio `alerts`»).

Las FK hacia `farms`, `nodes` e `irrigation_commands` se declaran por nombre de tabla: alerts
no importa los models de otros dominios (`AGENTS.md`).
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base

# Qué condición la generó: `threshold` es una lectura que cruzó una regla de `alert_rules`;
# `anomaly`, un hallazgo del detector `quality` en las lecturas del nodo (ADR 0013).
KINDS = ("node_offline", "irrigation_failed", "threshold", "anomaly")
SEVERITIES = ("info", "warning", "critical")
STATUSES = ("new", "seen", "resolved")
# Las variables de `telemetry.v2` que admiten un umbral (`light_detected` solo dice sí o no).
METRICS = ("soil_moisture_pct", "air_temperature_c", "air_humidity_pct")
OPERATORS = ("<", "<=", ">", ">=")
_OPEN_OFFLINE = "kind = 'node_offline' AND status <> 'resolved'"
_OPEN_THRESHOLD = "kind = 'threshold' AND status <> 'resolved'"
_OPEN_ANOMALY = "kind = 'anomaly' AND status <> 'resolved'"
_JSON = JSON().with_variant(JSONB, "postgresql")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class AlertRule(Base):
    """Un umbral de una variable para toda una finca (`node_id` nulo) o para uno de sus nodos
    (RF-12). La finca es obligatoria: así la FK compuesta revisa que el nodo sea de ella."""

    __tablename__ = "alert_rules"
    __table_args__ = (
        ForeignKeyConstraint(
            ["node_id", "farm_id"], ["nodes.id", "nodes.farm_id"], name="fk_alert_rules_node_farm"
        ),
        CheckConstraint(_in("metric_key", METRICS), name="ck_alert_rules_metric_key"),
        CheckConstraint(_in("operator", OPERATORS), name="ck_alert_rules_operator"),
        CheckConstraint(_in("severity", SEVERITIES), name="ck_alert_rules_severity"),
        Index("ix_alert_rules_farm_active", "farm_id", "is_active"),
        Index("ix_alert_rules_node_active", "node_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    node_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    name: Mapped[str] = mapped_column(String(100))
    metric_key: Mapped[str] = mapped_column(String(80))
    operator: Mapped[str] = mapped_column(String(4))
    threshold_value: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    severity: Mapped[str] = mapped_column(String(12))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Alert(Base):
    """Una alerta de la finca, de un nodo o de una orden de riego (RF-13)."""

    __tablename__ = "alerts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["node_id", "farm_id"], ["nodes.id", "nodes.farm_id"], name="fk_alerts_node_farm"
        ),
        CheckConstraint(_in("kind", KINDS), name="ck_alerts_kind"),
        CheckConstraint(_in("severity", SEVERITIES), name="ck_alerts_severity"),
        CheckConstraint(_in("status", STATUSES), name="ck_alerts_status"),
        CheckConstraint(
            "(status = 'resolved') = (resolved_at IS NOT NULL)", name="ck_alerts_resolved_at"
        ),
        CheckConstraint(
            "kind <> 'irrigation_failed' OR command_id IS NOT NULL", name="ck_alerts_command"
        ),
        CheckConstraint("kind <> 'node_offline' OR node_id IS NOT NULL", name="ck_alerts_node"),
        CheckConstraint(
            "kind <> 'threshold' OR (rule_id IS NOT NULL AND node_id IS NOT NULL)",
            name="ck_alerts_rule",
        ),
        CheckConstraint(
            "kind <> 'anomaly' OR (node_id IS NOT NULL AND check_key IS NOT NULL"
            " AND model_version IS NOT NULL)",
            name="ck_alerts_anomaly",
        ),
        CheckConstraint("(feedback IS NULL) = (feedback_at IS NULL)", name="ck_alerts_feedback_at"),
        Index("ix_alerts_farm_status_created", "farm_id", "status", text("created_at DESC")),
        Index("ix_alerts_node_created", "node_id", text("created_at DESC")),
        # Una alerta por orden de riego, aunque dos procesos revisen a la vez.
        Index(
            "uq_alerts_command_id",
            "command_id",
            unique=True,
            postgresql_where=text("command_id IS NOT NULL"),
            sqlite_where=text("command_id IS NOT NULL"),
        ),
        # Una sola alerta abierta de «nodo desconectado» por nodo: si se reconecta y se vuelve
        # a caer antes de que alguien la resuelva, no se repite.
        Index(
            "uq_alerts_open_node_offline",
            "node_id",
            unique=True,
            postgresql_where=text(_OPEN_OFFLINE),
            sqlite_where=text(_OPEN_OFFLINE),
        ),
        Index("ix_alerts_rule_id", "rule_id"),
        # Una sola alerta abierta por regla y nodo: mientras nadie la resuelva, la variable
        # puede seguir fuera del umbral sin llenar la lista.
        Index(
            "uq_alerts_open_threshold",
            "rule_id",
            "node_id",
            unique=True,
            postgresql_where=text(_OPEN_THRESHOLD),
            sqlite_where=text(_OPEN_THRESHOLD),
        ),
        # Una sola alerta abierta por falla y nodo, como las de umbral.
        Index(
            "uq_alerts_open_anomaly",
            "node_id",
            "check_key",
            unique=True,
            postgresql_where=text(_OPEN_ANOMALY),
            sqlite_where=text(_OPEN_ANOMALY),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    node_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    rule_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("alert_rules.id", name="fk_alerts_rule_id")
    )
    command_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("irrigation_commands.command_id")
    )
    kind: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12), server_default=text("'new'"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Primera vez que una web la mostró (P-10, RNF-04): la latencia de V5 se mide contra
    # `created_at`. Hora del servidor al recibir el aviso, no la del navegador.
    displayed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Solo en `anomaly` (ADR 0013): qué revisión del detector (`soil_stuck`…), con qué versión y
    # con qué números (`{"hours": 8, "soil_moisture_pct": 43.2}`).
    check_key: Mapped[str | None] = mapped_column(String(40))
    model_version: Mapped[str | None] = mapped_column(String(40))
    evidence: Mapped[dict[str, Any] | None] = mapped_column(_JSON)
    # «¿Fue correcta?»: la respuesta de quien la revisó es la etiqueta real que hoy falta para
    # medir y entrenar el detector. FK por nombre de tabla (alerts no importa auth); RESTRICT
    # hace que quien respondió se desactive en vez de borrarse, como con el resto del historial.
    feedback: Mapped[bool | None] = mapped_column(Boolean)
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    feedback_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", name="fk_alerts_feedback_by", ondelete="RESTRICT")
    )
