"""Tablas del dominio farms: fincas, lotes, cultivos (`modelo-datos.md` §5) y los elementos
del levantamiento de la finca (ADR 0012)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin

from .features import FEATURE_KINDS

_JSON = JSON().with_variant(JSONB, "postgresql")


class Farm(TimestampMixin, Base):
    """Finca. `mqtt_farm_id` es el identificador público (tópicos MQTT y API)."""

    __tablename__ = "farms"
    __table_args__ = (
        CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_farms_latitude"),
        CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_farms_longitude"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    mqtt_farm_id: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    municipality: Mapped[str] = mapped_column(String(120))
    latitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal] = mapped_column(Numeric(9, 6))


class Plot(Base):
    """Lote de una finca."""

    __tablename__ = "plots"
    __table_args__ = (
        UniqueConstraint("farm_id", "name", name="uq_plots_farm_id_name"),
        # Destino de la FK compuesta de nodes: impide poner un nodo en el lote de otra finca.
        UniqueConstraint("id", "farm_id", name="uq_plots_id_farm_id"),
        CheckConstraint("area_ha > 0", name="ck_plots_area_ha"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    name: Mapped[str] = mapped_column(String(100))
    area_ha: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Crop(Base):
    """Variedad sembrada en un lote (Hass, Lorena, criollo u otra)."""

    __tablename__ = "crops"
    __table_args__ = (Index("ix_crops_plot_id", "plot_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plots.id"))
    variety: Mapped[str] = mapped_column(String(50))
    planted_at: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class FarmFeature(TimestampMixin, Base):
    """Un elemento del levantamiento de la finca (ADR 0012): el lindero, el contorno de un
    lote, una tubería, una válvula, una hilera de árboles, el sitio previsto de un nodo…

    `geometry` es GeoJSON (`Point`, `LineString` o `Polygon`) en `[longitud, latitud]`,
    validado por `features.validate_feature`. `properties` guarda lo propio de cada tipo
    (diámetro de la tubería, marco de siembra). Borrar el lote borra lo que se levantó en él.
    `node_id` dice qué nodo va en un sitio de nodo (uno por nodo); el sitio queda en el lote
    del nodo.
    """

    __tablename__ = "farm_features"
    __table_args__ = (
        # Con la finca en la FK, un elemento no puede apuntar al lote de otra finca.
        ForeignKeyConstraint(
            ["plot_id", "farm_id"],
            ["plots.id", "plots.farm_id"],
            name="fk_farm_features_plot_farm",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            f"kind IN ({', '.join(repr(kind) for kind in FEATURE_KINDS)})",
            name="ck_farm_features_kind",
        ),
        # Igual que el lote: el nodo tiene que ser de la misma finca. Los nodos no se borran
        # (se retiran), así que no hace falta `ondelete`.
        ForeignKeyConstraint(
            ["node_id", "farm_id"],
            ["nodes.id", "nodes.farm_id"],
            name="fk_farm_features_node_farm",
        ),
        CheckConstraint("kind <> 'plot' OR plot_id IS NOT NULL", name="ck_farm_features_plot"),
        CheckConstraint("node_id IS NULL OR kind = 'node_site'", name="ck_farm_features_node_site"),
        CheckConstraint(
            "kind <> 'boundary' OR plot_id IS NULL", name="ck_farm_features_boundary_plot"
        ),
        CheckConstraint("accuracy_m >= 0", name="ck_farm_features_accuracy"),
        Index("ix_farm_features_farm_kind", "farm_id", "kind"),
        # Un solo lindero por finca y un solo contorno por lote.
        Index(
            "uq_farm_features_boundary",
            "farm_id",
            unique=True,
            postgresql_where=text("kind = 'boundary'"),
            sqlite_where=text("kind = 'boundary'"),
        ),
        Index(
            "uq_farm_features_plot_outline",
            "plot_id",
            unique=True,
            postgresql_where=text("kind = 'plot'"),
            sqlite_where=text("kind = 'plot'"),
        ),
        Index(
            "uq_farm_features_node_site",
            "node_id",
            unique=True,
            postgresql_where=text("node_id IS NOT NULL"),
            sqlite_where=text("node_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"))
    plot_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    node_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    kind: Mapped[str] = mapped_column(String(20))
    name: Mapped[str | None] = mapped_column(String(100))
    geometry: Mapped[dict[str, Any]] = mapped_column(_JSON)
    properties: Mapped[dict[str, Any]] = mapped_column(_JSON, default=dict)
    accuracy_m: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
