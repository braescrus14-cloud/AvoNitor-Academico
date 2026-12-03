"""Lo que entra y sale del dominio water."""

import uuid
from datetime import date, datetime
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

SourceKind = Literal["well", "tank", "network"]
# [PROVISIONAL] Topes para rechazar errores de digitación: un pozo de finca pequeña no pasa de
# unos cientos de metros cúbicos, y una bomba de riego por goteo, de unos cientos de L/min.
MAX_CAPACITY_L = 5_000_000
MAX_PUMP_FLOW_LPM = 2_000
# Días que puede pedir el histórico de agua: dos meses cubren la temporada seca.
MAX_HISTORY_DAYS = 62


class PumpCreate(BaseModel):
    """Una bomba nueva. `node_ids` son los nodos que riega; un nodo que ya tenía bomba pasa
    a esta."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    source_kind: SourceKind
    source_capacity_l: float | None = Field(default=None, gt=0, le=MAX_CAPACITY_L)
    max_flow_lpm: float | None = Field(default=None, gt=0, le=MAX_PUMP_FLOW_LPM)
    node_ids: list[uuid.UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def network_has_no_capacity(self) -> Self:
        """La red no se acaba: no tiene capacidad que medir."""
        if self.source_kind == "network" and self.source_capacity_l is not None:
            raise ValueError("Una bomba de la red no lleva capacidad de la fuente")
        return self


class PumpUpdate(BaseModel):
    """Cambios de una bomba, solo los enviados. `source_capacity_l` y `max_flow_lpm` se
    pueden dejar vacíos; `node_ids` reemplaza la lista de nodos que riega."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=80)
    source_capacity_l: float | None = Field(default=None, gt=0, le=MAX_CAPACITY_L)
    max_flow_lpm: float | None = Field(default=None, gt=0, le=MAX_PUMP_FLOW_LPM)
    node_ids: list[uuid.UUID] | None = None

    @model_validator(mode="after")
    def name_and_nodes_not_cleared(self) -> Self:
        cleared = {name for name in self.model_fields_set if getattr(self, name) is None}
        if cleared & {"name", "node_ids"}:
            raise ValueError("No se pueden dejar vacíos: el nombre ni la lista de nodos")
        return self

    def changes(self) -> dict[str, Any]:
        """Solo los campos enviados, sin los nodos, con su valor."""
        return {name: getattr(self, name) for name in self.model_fields_set - {"node_ids"}}


class WaterLevelCreate(BaseModel):
    """Una medición a mano del agua que hay en la fuente."""

    model_config = ConfigDict(extra="forbid")

    level_l: float = Field(ge=0, le=MAX_CAPACITY_L)
    measured_at: datetime


class WaterLevel(BaseModel):
    """El agua de la fuente: la última medición y lo que se estima que queda.

    `used_since_l` son los litros que regaron los nodos de la bomba desde la medición, y
    `available_pct` es `None` si no se conoce la capacidad.
    """

    measured_l: float
    measured_at: datetime
    used_since_l: float
    available_l: float
    available_pct: float | None


class PumpRead(BaseModel):
    """Una bomba con sus nodos, el agua de su fuente y los litros que regó hoy y en total."""

    id: uuid.UUID
    farm_id: uuid.UUID
    name: str
    source_kind: SourceKind
    source_capacity_l: float | None
    max_flow_lpm: float | None
    node_ids: list[uuid.UUID]
    level: WaterLevel | None
    water_today_l: float
    water_total_l: float


class WaterDay(BaseModel):
    """Litros que regaron los nodos de una bomba en un día de la finca."""

    day: date
    water_l: float


class PumpWaterHistory(BaseModel):
    """Litros por día de una bomba, del día más viejo al de hoy, y su suma."""

    pump_id: uuid.UUID
    days: list[WaterDay]
    total_l: float
