"""Lo que entra y sale del dominio irrigation."""

import math
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from avonitor_core.utc import as_utc

from .models import HAND_WATERING_MAX_DURATION_MIN, HAND_WATERING_MAX_WATER_L

Trigger = Literal["manual", "automatic"]
Action = Literal["start", "stop"]
Origin = Literal["manual", "automatic", "schedule"]
# `pending` es la orden sin ack todavía (ADR 0008); los demás, el último ack del nodo.
CommandStatus = Literal["pending", "accepted", "rejected", "completed"]

# Lo que admite `irrigation-command.v1` y lo mínimo de un riego manual (DEC-003).
MAX_DURATION_S = 3600
MIN_MANUAL_DURATION_S = 60
# Rangos de los ajustes del nodo (RF-20): los mismos CHECK de `irrigation_node_settings`.
SOIL_TRIGGER_RANGE_PCT = (5, 95)
READ_INTERVAL_RANGE_S = (10, 3600)
MAX_NOMINAL_FLOW_LPM = 200
# El único ajuste que cambia cualquier usuario con acceso a la finca (RF-15); el resto, `admin`.
FARMER_SETTINGS = frozenset({"automatic_mode"})


class AiModelCreate(BaseModel):
    """Una versión exportada por `ml/` (`metadata.json`)."""

    name: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=60)
    algorithm: str = Field(min_length=1, max_length=100)
    trained_at: datetime | None = None
    # En el orden en que el modelo las recibe.
    features: list[str] = Field(min_length=1)
    metrics: dict[str, Any] | None = None
    threshold: Decimal = Field(ge=0, le=1, max_digits=4, decimal_places=3)

    @field_validator("features")
    @classmethod
    def distinct_names(cls, features: list[str]) -> list[str]:
        """Una feature repetida o vacía haría ambiguo el vector de `recommendations.inputs`."""
        if any(not name.strip() for name in features):
            raise ValueError("Una feature no tiene nombre")
        if len(set(features)) != len(features):
            raise ValueError("Hay features repetidas")
        return features


class AiModelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    version: str
    algorithm: str
    trained_at: datetime | None
    features: list[str]
    metrics: dict[str, Any] | None
    threshold: float
    is_active: bool

    @field_validator("trained_at")
    @classmethod
    def in_utc(cls, moment: datetime | None) -> datetime | None:
        """SQLite entrega la hora sin zona; la salida del core va en UTC."""
        return None if moment is None else as_utc(moment)


class QualityFindingRead(BaseModel):
    """Una revisión del detector `quality` que se cumplió, con los números en que se basa."""

    check: str = Field(min_length=1, max_length=40)
    severity: Literal["info", "warning"]
    evidence: dict[str, float]


class ReadingQualityRead(BaseModel):
    """La revisión de calidad de la lectura hecha con una recomendación (ADR 0013)."""

    model_version: str = Field(min_length=1, max_length=40)
    findings: list[QualityFindingRead]


class RecommendationQualityRead(BaseModel):
    """Solo la revisión de calidad de una recomendación y cuándo se hizo. Las alertas del
    detector la leen cada pocos segundos: sin `inputs` ni el modelo, cada lectura pesa poco."""

    created_at: datetime
    quality: ReadingQualityRead | None


class RecommendationCreate(BaseModel):
    """Resultado de un análisis. Sin `model_id` es el que no pudo consultar el modelo."""

    node_id: uuid.UUID
    model_id: uuid.UUID | None
    irrigation_recommended: bool
    probability: float | None = Field(default=None, ge=0, le=1)
    # Vector completo que vio el modelo. `None` es una feature sin dato.
    inputs: dict[str, float | None]
    trigger: Trigger
    reason: str | None = Field(default=None, min_length=1)
    # `None`: no se pudo revisar (inferencia caída) o la recomendación es de antes del detector.
    quality: ReadingQualityRead | None = None

    @field_validator("inputs")
    @classmethod
    def missing_as_none(cls, inputs: dict[str, float | None]) -> dict[str, float | None]:
        """`ml/` marca un dato faltante con NaN, que no cabe en JSONB: se guarda como `null`."""
        return {
            name: None if value is None or not math.isfinite(value) else value
            for name, value in inputs.items()
        }

    @model_validator(mode="after")
    def no_model_no_irrigation(self) -> Self:
        """Si la inferencia no respondió, no se riega y se dice por qué (tarjeta 14)."""
        if self.model_id is None:
            if self.irrigation_recommended or self.probability is not None or not self.reason:
                raise ValueError(
                    "Sin modelo no hay probabilidad ni se recomienda regar, y el motivo es"
                    " obligatorio"
                )
        elif self.probability is None:
            raise ValueError("Con modelo, la probabilidad es obligatoria")
        return self


class RecommendationRead(BaseModel):
    id: uuid.UUID
    node_id: uuid.UUID
    model_id: uuid.UUID | None
    model_version: str | None
    irrigation_recommended: bool
    probability: float | None
    inputs: dict[str, float | None]
    trigger: Trigger
    reason: str | None
    quality: ReadingQualityRead | None = None
    created_at: datetime


class NodeSettingsRead(BaseModel):
    """Ajustes de riego de un nodo. `updated_at` es `None` si nunca se ajustaron."""

    node_id: uuid.UUID
    automatic_mode: bool
    max_duration_s: int
    soil_moisture_trigger_pct: float
    read_interval_s: int
    nominal_flow_lpm: float | None
    updated_by: uuid.UUID | None
    updated_at: datetime | None


class NodeSettingsUpdate(BaseModel):
    """Ajustes que cambian, solo los enviados. `nominal_flow_lpm=None` deja de estimar litros;
    los demás no admiten `None`."""

    model_config = ConfigDict(extra="forbid")

    automatic_mode: bool | None = None
    max_duration_s: int | None = Field(default=None, ge=MIN_MANUAL_DURATION_S, le=MAX_DURATION_S)
    soil_moisture_trigger_pct: float | None = Field(
        default=None, ge=SOIL_TRIGGER_RANGE_PCT[0], le=SOIL_TRIGGER_RANGE_PCT[1]
    )
    read_interval_s: int | None = Field(
        default=None, ge=READ_INTERVAL_RANGE_S[0], le=READ_INTERVAL_RANGE_S[1]
    )
    nominal_flow_lpm: float | None = Field(default=None, gt=0, le=MAX_NOMINAL_FLOW_LPM)

    @model_validator(mode="after")
    def only_flow_can_be_cleared(self) -> Self:
        """Sin modo, máximo, umbral o intervalo el nodo no sabría cómo regar."""
        cleared = {name for name in self.model_fields_set if getattr(self, name) is None}
        if cleared - {"nominal_flow_lpm"}:
            raise ValueError(f"No se pueden dejar vacíos: {', '.join(sorted(cleared))}")
        return self

    def changes(self) -> dict[str, Any]:
        """Solo los campos enviados, con su valor."""
        return {name: getattr(self, name) for name in self.model_fields_set}


class CommandCreate(BaseModel):
    """Orden de riego por registrar. El ingestor la envía después (ADR 0008)."""

    node_id: uuid.UUID
    action: Action
    duration_s: int | None = Field(default=None, ge=1, le=MAX_DURATION_S)
    origin: Origin
    requested_by: uuid.UUID | None = None
    recommendation_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def safe_command(self) -> Self:
        """Nunca un `start` sin duración: el nodo corta el relé al cumplirla (tarjeta 14)."""
        if self.action == "start" and self.duration_s is None:
            raise ValueError("Una orden start necesita duration_s")
        if self.action == "stop" and self.duration_s is not None:
            raise ValueError("Una orden stop no lleva duration_s")
        manual_start = self.action == "start" and self.origin == "manual"
        if manual_start and self.duration_s < MIN_MANUAL_DURATION_S:
            raise ValueError(f"Un riego manual dura al menos {MIN_MANUAL_DURATION_S} s")
        if (self.origin == "manual") != (self.requested_by is not None):
            raise ValueError("Solo una orden manual tiene autor, y siempre lo tiene")
        return self


class CommandRead(BaseModel):
    """Una orden con su estado. `status` y `detail` salen de los acks del nodo."""

    command_id: uuid.UUID
    node_id: uuid.UUID
    recommendation_id: uuid.UUID | None
    requested_by: uuid.UUID | None
    action: Action
    duration_s: int | None
    origin: Origin
    issued_at: datetime
    status: CommandStatus
    detail: str | None
    finished_at: datetime | None
    end_reason: str | None
    water_volume_l: float | None
    water_volume_source: str | None


class ActiveCommand(BaseModel):
    """El riego en curso o por empezar. `ends_at` es cuándo corta el nodo si nadie lo apaga."""

    command_id: uuid.UUID
    origin: Origin
    issued_at: datetime
    duration_s: int
    ends_at: datetime
    status: CommandStatus
    water_volume_l: float | None


class NodeIrrigationStatus(BaseModel):
    """Estado de riego de un nodo para la pantalla de Riego (`GET /irrigation/nodes/{id}`).

    `rain_probability_pct` es la mayor probabilidad de lluvia de las próximas 24 h del último
    pronóstico, la misma que veta el riego automático; `None` sin pronóstico.
    `rain_blocks_irrigation` dice si esa probabilidad lo veta (DEC-004): la pantalla lo avisa
    al confirmar un riego manual, pero no lo impide.
    """

    node_id: uuid.UUID
    online: bool
    valve_open: bool
    automatic_mode: bool
    max_duration_s: int
    active_command: ActiveCommand | None
    water_today_l: float
    rain_probability_pct: float | None = None
    rain_blocks_irrigation: bool = False


AckStatus = Literal["accepted", "rejected", "completed"]


class CommandAck(BaseModel):
    """Ack del nodo (`irrigation-command.v1`) ya validado por el ingestor."""

    command_id: uuid.UUID
    status: AckStatus
    detail: str | None = Field(default=None, max_length=200)
    received_at: datetime


class IrrigationHour(BaseModel):
    """Una hora UTC `[hour, hour + 1 h)` y cuánto se regó en ella."""

    hour: datetime
    irrigated: bool
    irrigated_s: int


class CommandTotals(BaseModel):
    """Riegos (`start`) de un periodo: cuántos, cuántos cumplieron su duración (`end_reason`
    `completed`) y los litros aplicados, sin contar los riegos sin litros."""

    count: int
    completed: int
    water_l: float


class AnalysisTotals(BaseModel):
    """Análisis del modelo de un periodo y cuántos recomendaron regar."""

    runs: int
    recommended: int


class RecommendationBatch(BaseModel):
    """Resultado de recomendar para varios nodos: lo guardado y los nodos que fallaron."""

    recommendations: list[RecommendationRead]
    failed: list[uuid.UUID]
    # Órdenes de riego automático que dejó la corrida programada.
    commands: list[CommandRead] = []


class ModelCardRead(BaseModel):
    """Ficha del modelo vigente (`GET /analysis/model`). `next_run_at` es `None` si el análisis
    programado nunca corrió o está atrasado."""

    model_version: str
    algorithm: str
    trained_at: datetime | None
    features: list[str]
    metrics: dict[str, Any]
    targets: dict[str, float]
    schedule_minutes: int
    next_run_at: datetime | None


# `hand_waterings.notes` es VARCHAR(200), como las notas del pH.
HAND_WATERING_NOTES_MAX_CHARS = 200


class HandWateringValues(BaseModel):
    """Lo que anota la persona de un riego a mano. La duración y los litros son opcionales:
    quien riega con manguera no siempre los sabe. Que `watered_at` no sea futura lo revisa el
    servicio, porque depende de la hora en que se anota."""

    watered_at: datetime
    duration_min: int | None = Field(default=None, ge=1, le=HAND_WATERING_MAX_DURATION_MIN)
    water_l: Decimal | None = Field(
        default=None, gt=0, le=HAND_WATERING_MAX_WATER_L, max_digits=5, decimal_places=1
    )
    notes: str | None = Field(default=None, max_length=HAND_WATERING_NOTES_MAX_CHARS)

    @field_validator("notes", mode="before")
    @classmethod
    def clean_notes(cls, notes: object) -> object:
        """Unas notas vacías o con solo espacios se guardan como `None`. El carácter NUL no
        cabe en un texto de PostgreSQL."""
        if not isinstance(notes, str):
            return notes
        if "\x00" in notes:
            raise ValueError("Las notas tienen el carácter NUL")
        return notes.strip() or None


class HandWateringCreate(HandWateringValues):
    """Un riego a mano con la finca, el nodo y la persona ya resueltos a UUID."""

    farm_id: uuid.UUID
    node_id: uuid.UUID
    recorded_by: uuid.UUID


class HandWateringRead(BaseModel):
    """Un riego a mano guardado. `recorded_by` es el UUID de quien lo anotó."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: uuid.UUID
    node_id: uuid.UUID
    watered_at: datetime
    duration_min: int | None
    water_l: float | None
    notes: str | None
    recorded_by: uuid.UUID

    @field_validator("watered_at")
    @classmethod
    def in_utc(cls, moment: datetime) -> datetime:
        """SQLite entrega la hora sin zona; la salida del core va en UTC."""
        return as_utc(moment)
