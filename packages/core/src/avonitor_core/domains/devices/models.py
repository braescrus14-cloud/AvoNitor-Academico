"""Tablas del dominio devices: nodos, sensores, actuadores y su estado (`modelo-datos.md` §5).

Las FK hacia `farms` y `plots` se declaran por nombre de tabla: devices no importa los
models de farms (`AGENTS.md`). `avonitor_core.models` registra todas las tablas juntas.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin

SENSOR_STATUSES = ("ok", "no_data", "offline", "planned")


class Node(TimestampMixin, Base):
    """Nodo ESP32. `mqtt_node_id` es único dentro de su finca (`nodo-01`)."""

    __tablename__ = "nodes"
    __table_args__ = (
        UniqueConstraint("farm_id", "mqtt_node_id", name="uq_nodes_farm_id_mqtt_node_id"),
        # Destino de las FK compuestas de alerts, alert_rules y manual_readings.
        UniqueConstraint("id", "farm_id", name="uq_nodes_id_farm_id"),
        ForeignKeyConstraint(
            ["plot_id", "farm_id"], ["plots.id", "plots.farm_id"], name="fk_nodes_plot_farm"
        ),
        Index("ix_nodes_plot_id_farm_id", "plot_id", "farm_id"),
        CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_nodes_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_nodes_longitude"),
        CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)", name="ck_nodes_coordinates_together"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    plot_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    mqtt_node_id: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(100))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())


class Sensor(Base):
    """Sensor instalado en un nodo."""

    __tablename__ = "sensors"
    __table_args__ = (UniqueConstraint("node_id", "sensor_key", name="uq_sensors_node_id_key"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    sensor_key: Mapped[str] = mapped_column(String(80))
    sensor_type: Mapped[str] = mapped_column(String(50))
    model: Mapped[str | None] = mapped_column(String(80))
    unit: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SensorStatus(Base):
    """Estado actual de un sensor, sin histórico (Sistema › Sensores)."""

    __tablename__ = "sensor_status"
    __table_args__ = (
        CheckConstraint(
            f"status IN ({', '.join(repr(s) for s in SENSOR_STATUSES)})",
            name="ck_sensor_status_status",
        ),
    )

    sensor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sensors.id"), primary_key=True)
    status: Mapped[str] = mapped_column(String(12))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Actuator(Base):
    """Relé, bomba o válvula de un nodo."""

    __tablename__ = "actuators"
    __table_args__ = (UniqueConstraint("node_id", "actuator_key", name="uq_actuators_node_id_key"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"))
    actuator_key: Mapped[str] = mapped_column(String(60))
    name: Mapped[str] = mapped_column(String(100))
    actuator_type: Mapped[str] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class NodeStatus(Base):
    """Último estado del nodo según `node-status.v1` (incluye el Last Will)."""

    __tablename__ = "node_status"
    __table_args__ = (CheckConstraint("uptime_s >= 0", name="ck_node_status_uptime_s"),)

    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("nodes.id"), primary_key=True)
    online: Mapped[bool] = mapped_column(Boolean)
    firmware_version: Mapped[str | None] = mapped_column(String(50))
    uptime_s: Mapped[int | None] = mapped_column(BigInteger)
    valve_open: Mapped[bool | None] = mapped_column(Boolean)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
