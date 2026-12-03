"""Tablas del dominio water (`modelo-datos.md`, dominio water).

Las FK hacia `farms`, `nodes` y `users` se declaran por nombre de tabla: water no importa los
models de otros dominios (`AGENTS.md`).
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin

# De dónde saca el agua la bomba: un pozo o un tanque tienen un volumen que se acaba; la red
# (acueducto o distrito de riego) no, y por eso no lleva capacidad.
SOURCE_KINDS = ("well", "tank", "network")


class Pump(TimestampMixin, Base):
    """Una bomba de la finca y su fuente de agua. Riega los nodos de `pump_nodes`."""

    __tablename__ = "pumps"
    __table_args__ = (
        UniqueConstraint("farm_id", "name", name="uq_pumps_farm_id_name"),
        CheckConstraint(
            f"source_kind IN ({', '.join(repr(k) for k in SOURCE_KINDS)})",
            name="ck_pumps_source_kind",
        ),
        CheckConstraint(
            "source_kind <> 'network' OR source_capacity_l IS NULL",
            name="ck_pumps_network_without_capacity",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    name: Mapped[str] = mapped_column(String(80))
    source_kind: Mapped[str] = mapped_column(String(10))
    # Volumen útil del pozo o del tanque; `None` en la red o si aún no se conoce.
    source_capacity_l: Mapped[Decimal | None] = mapped_column(Numeric(12, 1))
    # Caudal máximo de la bomba según su placa: la web compara con él el caudal de los nodos.
    max_flow_lpm: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))


class PumpNode(Base):
    """Qué bomba riega cada nodo. Un nodo tiene a lo sumo una bomba."""

    __tablename__ = "pump_nodes"
    __table_args__ = (Index("ix_pump_nodes_pump_id", "pump_id"),)

    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), primary_key=True)
    pump_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pumps.id", ondelete="CASCADE"))


class WaterLevelReading(Base):
    """Una medición del agua que hay en la fuente, hecha a mano (varilla o regla del tanque).

    Desde la última medición, el core descuenta los litros que regaron los nodos de la bomba.
    """

    __tablename__ = "water_level_readings"
    __table_args__ = (
        CheckConstraint("level_l >= 0", name="ck_water_level_readings_level"),
        Index("ix_water_level_readings_pump_id_measured_at", "pump_id", "measured_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    pump_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("pumps.id", ondelete="CASCADE"))
    level_l: Mapped[Decimal] = mapped_column(Numeric(12, 1))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
