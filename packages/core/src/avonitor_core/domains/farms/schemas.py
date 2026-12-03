"""Entradas y salidas del dominio farms."""

import uuid
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

# Identificador público en minúsculas y con guiones (`contracts/mqtt-topics.md`): `finca-uts`.
PUBLIC_ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class FarmCreate(BaseModel):
    mqtt_farm_id: str = Field(max_length=40, pattern=PUBLIC_ID_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    municipality: str = Field(min_length=1, max_length=120)
    latitude: Decimal = Field(ge=-90, le=90, decimal_places=6)
    longitude: Decimal = Field(ge=-180, le=180, decimal_places=6)


class FarmUpdate(BaseModel):
    """Cambios a los datos de una finca; lo que no venga no cambia. El identificador de los
    tópicos (`mqtt_farm_id`) no se cambia: sus nodos lo tienen configurado."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    municipality: str | None = Field(default=None, min_length=1, max_length=120)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, decimal_places=6)


class FarmRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mqtt_farm_id: str
    name: str
    municipality: str
    latitude: Decimal
    longitude: Decimal


class PlotCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    # `plots.area_ha` es NUMERIC(10,2): un número más largo no cabe en la columna.
    area_ha: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class PlotUpdate(BaseModel):
    """Cambios a un lote; lo que no venga no cambia. El área no se borra mandando `null`."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    area_ha: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class PlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    farm_id: uuid.UUID
    name: str
    area_ha: Decimal | None


class CropCreate(BaseModel):
    variety: str = Field(min_length=1, max_length=50)
    planted_at: date | None = None


class CropRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plot_id: uuid.UUID
    variety: str
    planted_at: date | None


def _to_centimeters(value: object) -> object:
    """La precisión del GPS redondeada al centímetro, que es lo que guarda la columna.

    El navegador la entrega con todos sus decimales (`4.837`); sin redondear, el esquema la
    rechazaba dentro del servicio y la API respondía 500 a un levantamiento válido.
    """
    if value is None or isinstance(value, bool) or not isinstance(value, int | float | Decimal):
        return value
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# Mismo tope que la columna `farm_features.accuracy_m` (NUMERIC(6,2)).
GpsAccuracy = Annotated[
    Annotated[Decimal, Field(ge=0, max_digits=6, decimal_places=2)] | None,
    BeforeValidator(_to_centimeters),
]


class FeatureCreate(BaseModel):
    """Un elemento del levantamiento (ADR 0012). La forma y las propiedades las revisa el
    servicio según su tipo (`features.validate_feature`); `plot_id` es obligatorio para el
    contorno de un lote y no va en el lindero. `node_id` solo va en un sitio de nodo, que
    queda en el lote del nodo. `accuracy_m` es la peor precisión del GPS entre sus puntos."""

    model_config = ConfigDict(extra="forbid")

    kind: str
    geometry: dict[str, Any]
    name: str | None = Field(default=None, min_length=1, max_length=100)
    plot_id: uuid.UUID | None = None
    node_id: uuid.UUID | None = None
    properties: dict[str, Any] = Field(default_factory=dict)
    accuracy_m: GpsAccuracy = None
    captured_at: datetime | None = None


class FeatureUpdate(BaseModel):
    """Cambios a un elemento; lo que no venga no cambia. El tipo y el lote no se cambian: se
    borra y se marca de nuevo. `properties` reemplaza las anteriores completas. `node_id`
    pone otro nodo en un sitio de nodo (y el sitio pasa al lote de ese nodo)."""

    model_config = ConfigDict(extra="forbid")

    geometry: dict[str, Any] | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    node_id: uuid.UUID | None = None
    properties: dict[str, Any] | None = None
    accuracy_m: GpsAccuracy = None
    captured_at: datetime | None = None


class FeatureRead(BaseModel):
    """Un elemento guardado con lo que se calcula de él: `area_ha` (polígonos), `length_m`
    (largo de una línea o perímetro de un polígono), `tree_count` (hilera con marco) y
    `warnings`, lo que parece un error de captura."""

    id: uuid.UUID
    farm_id: uuid.UUID
    plot_id: uuid.UUID | None
    node_id: uuid.UUID | None
    kind: str
    name: str | None
    geometry: dict[str, Any]
    properties: dict[str, Any]
    accuracy_m: Decimal | None
    captured_at: datetime | None
    created_at: datetime
    updated_at: datetime
    area_ha: float | None
    length_m: float | None
    tree_count: int | None
    warnings: list[str]
