"""Tablas del dominio reports (`modelo-datos.md` §5, «Dominio `reports`»).

Las FK hacia `users` y `nodes` se declaran por nombre de tabla: reports no importa los models
de otros dominios (`AGENTS.md`).
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin

# `failed` queda para una generación que falle; hoy el reporte se arma al pedirlo y nace
# `ready` (`modelo-datos.md` §12: la generación asincrónica está por confirmar).
STATUSES = ("generating", "ready", "failed")


class Report(TimestampMixin, Base):
    """Un reporte de un periodo. `summary` es la foto que armó el core al generarlo."""

    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint("to_at > from_at", name="ck_reports_range"),
        CheckConstraint(
            f"status IN ({', '.join(repr(s) for s in STATUSES)})", name="ck_reports_status"
        ),
        Index("ix_reports_created_by_created_at", "created_by", "created_at"),
        Index("ix_reports_status_created_at", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # Quien lo pidió. RESTRICT: un usuario con reportes se desactiva en vez de borrarse (P-27).
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(150))
    from_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    to_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(12))
    summary: Mapped[dict[str, Any] | None] = mapped_column(JSON().with_variant(JSONB, "postgresql"))


class ReportNode(Base):
    """Un nodo incluido en un reporte."""

    __tablename__ = "report_nodes"
    __table_args__ = (Index("ix_report_nodes_node_id_report_id", "node_id", "report_id"),)

    report_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reports.id"), primary_key=True)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), primary_key=True)
