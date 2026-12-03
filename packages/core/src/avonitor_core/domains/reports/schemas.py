"""Entradas y salidas del dominio reports."""

import uuid
from datetime import datetime, timedelta
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from avonitor_core.domains.irrigation.schemas import AnalysisTotals, CommandTotals
from avonitor_core.domains.telemetry.schemas import HistorySummary
from avonitor_core.utc import as_utc

# `datos-api.md`: un reporte cubre hasta 90 días, como el histórico.
MAX_REPORT_RANGE = timedelta(days=90)
TITLE_MAX_CHARS = 150

ReportStatus = Literal["generating", "ready", "failed"]


class ReportCreate(BaseModel):
    """Lo que pide la persona, con los nodos ya resueltos a UUID y vistos por ella."""

    title: str = Field(min_length=1, max_length=TITLE_MAX_CHARS, pattern=r"^[^\x00]*$")
    from_at: datetime
    to_at: datetime
    node_ids: list[uuid.UUID] = Field(min_length=1)
    created_by: uuid.UUID

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, title: object) -> object:
        return title.strip() if isinstance(title, str) else title

    @field_validator("from_at", "to_at")
    @classmethod
    def in_utc(cls, moment: datetime) -> datetime:
        """Una hora sin zona se toma como UTC."""
        return as_utc(moment)

    @field_validator("node_ids")
    @classmethod
    def distinct_nodes(cls, node_ids: list[uuid.UUID]) -> list[uuid.UUID]:
        """Un nodo repetido saldría dos veces en el resumen: se deja una, en su orden."""
        return list(dict.fromkeys(node_ids))

    @model_validator(mode="after")
    def valid_range(self) -> Self:
        if self.from_at >= self.to_at:
            raise ValueError("La fecha inicial debe ser anterior a la final")
        if self.to_at - self.from_at > MAX_REPORT_RANGE:
            raise ValueError(f"El reporte no puede pasar de {MAX_REPORT_RANGE.days} días")
        return self


class NodeSummary(BaseModel):
    """Promedio, mínimo y máximo de cada variable de `telemetry.v2` de un nodo."""

    node_id: uuid.UUID
    variables: dict[str, HistorySummary]


class ReportSummary(BaseModel):
    """Resumen del periodo que se guarda en `reports.summary`. Los nodos van en UUID: quien lo
    muestra los traduce a su identificador público y su nombre."""

    nodes: list[NodeSummary]
    irrigation: CommandTotals
    analysis: AnalysisTotals
    alerts: int


class ReportRead(BaseModel):
    """Un reporte con sus nodos en el orden en que se pidieron."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    from_at: datetime
    to_at: datetime
    node_ids: list[uuid.UUID]
    created_at: datetime
    created_by: uuid.UUID
    status: ReportStatus
    summary: ReportSummary | None

    @field_validator("from_at", "to_at", "created_at")
    @classmethod
    def read_in_utc(cls, moment: datetime) -> datetime:
        """SQLite entrega la hora sin zona; la salida del core va en UTC."""
        return as_utc(moment)
