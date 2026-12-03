"""Entradas y salidas del dominio telemetry. Los rangos son los de `telemetry.v2`."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from avonitor_core.db import BIGINT_MAX, INTEGER_MAX, INTEGER_MIN
from avonitor_core.utc import as_utc

from .calibration import MIN_SPAN_ADC

RejectionReason = Literal[
    "invalid_json", "schema_mismatch", "out_of_range", "unknown_node", "node_mismatch"
]

# Largo de las columnas de texto de `rejected_readings` (`models.py`). `detail` guarda solo
# el error del validador.
REJECTION_FIELD_MAX_CHARS = 80
REJECTION_DETAIL_MAX_CHARS = 300
REJECTION_SCHEMA_MAX_CHARS = 30

# `battery_v` es NUMERIC(6,3): 999.999 es lo más grande que cabe.
BATTERY_V_MAX = Decimal("999.999")


def fit_text(value: object, max_chars: int) -> object:
    """Deja un texto de afuera listo para una columna de PostgreSQL.

    Quita el carácter NUL (PostgreSQL no lo acepta en un texto), cambia por `?` lo que no se
    puede escribir en UTF-8 (un sustituto suelto de JSON) y corta al largo de la columna.
    Lo que no es texto pasa igual, para que lo valide el campo.
    """
    if not isinstance(value, str):
        return value
    clean = value.replace("\x00", "").encode("utf-8", "replace").decode("utf-8")
    return clean[:max_chars]


class ReadingValues(BaseModel):
    """Valores medidos. `None` es «no se midió», nunca cero."""

    soil_moisture_pct: Decimal | None = Field(default=None, ge=0, le=100)
    soil_adc_raw: int | None = Field(default=None, ge=0, le=4095)
    air_temperature_c: Decimal | None = Field(default=None, ge=-20, le=60)
    air_humidity_pct: Decimal | None = Field(default=None, ge=0, le=100)
    light_detected: bool | None = None


class TelemetryReadingCreate(ReadingValues):
    """Mensaje `telemetry.v2` ya validado por el ingestor, con el nodo resuelto a UUID."""

    node_id: uuid.UUID
    observed_at: datetime
    received_at: datetime
    seq: int | None = Field(default=None, ge=0, le=BIGINT_MAX)
    sensors: dict[str, float] | None = None
    battery_v: Decimal | None = Field(default=None, ge=0, le=BATTERY_V_MAX)
    rssi_dbm: int | None = Field(default=None, ge=INTEGER_MIN, le=INTEGER_MAX)
    schema_version: str = Field(max_length=30)

    @field_validator("sensors")
    @classmethod
    def sensor_keys_fit_jsonb(cls, sensors: dict[str, float] | None) -> dict[str, float] | None:
        """Una clave con NUL no cabe en JSONB: PostgreSQL rechazaría la lectura entera."""
        if sensors is not None and any("\x00" in key for key in sensors):
            raise ValueError("Una clave de sensors tiene el carácter NUL")
        return sensors


class TelemetryReadingRead(TelemetryReadingCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class RecordOutcome(BaseModel):
    """Resultado de guardar una lectura. `duplicate` es un reenvío de QoS 1 que no se guardó."""

    reading_id: int
    duplicate: bool


class RejectedReadingCreate(BaseModel):
    """Mensaje descartado. `node_id` es `None` cuando el tópico no es de un nodo registrado."""

    node_id: uuid.UUID | None = None
    mqtt_farm_id: str = Field(max_length=40)
    mqtt_node_id: str = Field(max_length=40)
    received_at: datetime
    observed_at: datetime | None = None
    reason: RejectionReason
    field: str | None = Field(default=None, max_length=REJECTION_FIELD_MAX_CHARS)
    detail: str | None = Field(default=None, max_length=REJECTION_DETAIL_MAX_CHARS)
    schema_version: str | None = Field(default=None, max_length=REJECTION_SCHEMA_MAX_CHARS)

    @field_validator("field", "detail", "schema_version", mode="before")
    @classmethod
    def fit_columns(cls, value: object, info: ValidationInfo) -> object:
        """Ajusta los textos que vienen del mensaje malo: el descarte no debe fallar por ellos.

        `field` y `schema_version` salen del propio mensaje descartado (una clave o un
        `schema` de cualquier largo), y `detail` es el error del validador.
        """
        max_chars = {
            "field": REJECTION_FIELD_MAX_CHARS,
            "detail": REJECTION_DETAIL_MAX_CHARS,
            "schema_version": REJECTION_SCHEMA_MAX_CHARS,
        }[info.field_name]
        return fit_text(value, max_chars)


class RejectedReadingRead(RejectedReadingCreate):
    """Un mensaje descartado ya guardado."""

    model_config = ConfigDict(from_attributes=True)

    id: int


class PacketLossRead(BaseModel):
    """Pérdida estimada por huecos de `seq`. `loss_pct` es `None` si no hubo lecturas."""

    received: int
    missing: int
    loss_pct: float | None


# Variables de `telemetry.v2` que se pueden graficar. `soil_ph` se anota a mano (`ManualVariable`).
TelemetryVariable = Literal[
    "soil_moisture_pct", "air_temperature_c", "air_humidity_pct", "light_detected"
]
HistoryInterval = Literal["5m", "1h", "1d"]


class RecentReading(BaseModel):
    """Una lectura cruda para las gráficas en vivo (`GET /telemetry/recent`)."""

    seq: int | None
    ts: datetime
    soil_moisture_pct: float | None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: bool | None


class RecentReadings(BaseModel):
    """Lecturas en orden cronológico. `interval_s` es la separación típica entre ellas, o
    `None` si hay menos de dos: el firmware lee cada 60 s y el simulador cada 5 s."""

    interval_s: int | None
    readings: list[RecentReading]


class HistoryPoint(BaseModel):
    """Agregado de un intervalo. En `light_detected`, `avg` es la fracción con luz (0-1)."""

    ts: datetime
    avg: float
    min: float
    max: float


class HistorySummary(BaseModel):
    """Agregado de todo el rango. Sus campos son `None` si no hubo lecturas."""

    avg: float | None
    min: float | None
    max: float | None


class VariableHistory(BaseModel):
    """Histórico de una variable de un nodo (`GET /telemetry/history`)."""

    variable: TelemetryVariable
    unit: str
    interval: HistoryInterval
    points: list[HistoryPoint]
    summary: HistorySummary


class HourlyReading(BaseModel):
    """Lecturas de la hora que termina en `hour`: las de `(hour − 1 h, hour]`.

    `readings` es cuántas llegaron. Los promedios van sin redondear y son `None` si ninguna
    trajo esa variable; `light_detected` es la fracción de lecturas con luz (0-1). El mínimo y
    el máximo del suelo dejan ver una sonda que se soltó o se conectó a mitad de hora.
    """

    hour: datetime
    readings: int
    soil_moisture_pct: float | None
    soil_moisture_min_pct: float | None = None
    soil_moisture_max_pct: float | None = None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: float | None


# Variables que se anotan a mano (`manual_readings.variable`).
ManualVariable = Literal["soil_ph"]
# `manual_readings.notes` es VARCHAR(200) (`datos-api.md`: `notes` ≤ 200).
MANUAL_NOTES_MAX_CHARS = 200


class ManualReadingValues(BaseModel):
    """Lo que anota la persona. El pH va de 0 a 14 con dos decimales (`NUMERIC(4,2)`). Que
    `measured_at` no sea futura lo revisa el servicio, porque depende de la hora en que se
    anota."""

    variable: ManualVariable = "soil_ph"
    value: Decimal = Field(ge=0, le=14, max_digits=4, decimal_places=2)
    measured_at: datetime
    notes: str | None = Field(default=None, max_length=MANUAL_NOTES_MAX_CHARS)

    @field_validator("notes", mode="before")
    @classmethod
    def clean_notes(cls, notes: object) -> object:
        """Unas notas vacías o con solo espacios no dicen nada: se guardan como `None`. El
        carácter NUL no cabe en un texto de PostgreSQL."""
        if not isinstance(notes, str):
            return notes
        if "\x00" in notes:
            raise ValueError("Las notas tienen el carácter NUL")
        return notes.strip() or None


class ManualReadingCreate(ManualReadingValues):
    """Una lectura manual con la finca, el nodo y la persona ya resueltos a UUID."""

    farm_id: uuid.UUID
    node_id: uuid.UUID | None = None
    recorded_by: uuid.UUID


class ManualReadingRead(BaseModel):
    """Una lectura manual guardada. `recorded_by` es el UUID de quien la anotó."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: uuid.UUID
    node_id: uuid.UUID | None
    variable: ManualVariable
    value: float
    measured_at: datetime
    recorded_by: uuid.UUID
    notes: str | None

    @field_validator("measured_at")
    @classmethod
    def in_utc(cls, moment: datetime) -> datetime:
        """SQLite entrega la hora sin zona; la salida del core va en UTC."""
        return as_utc(moment)


class SoilCalibrationValues(BaseModel):
    """La calibración que escribe una persona: ADC con la sonda seca y con la sonda en agua."""

    dry_adc: int = Field(ge=0, le=4095)
    wet_adc: int = Field(ge=0, le=4095)

    @model_validator(mode="after")
    def dry_above_wet(self) -> "SoilCalibrationValues":
        """Más ADC es más seco: el seco va arriba y separado del mojado."""
        if self.dry_adc - self.wet_adc < MIN_SPAN_ADC:
            raise ValueError(f"El ADC seco debe superar al mojado en por lo menos {MIN_SPAN_ADC}")
        return self


class SoilCalibrationRead(SoilCalibrationValues):
    """La calibración en uso de un nodo. `source` es `firmware` si nunca se cambió."""

    node_id: uuid.UUID
    source: Literal["firmware", "auto", "manual"]
    updated_by: uuid.UUID | None = None
    updated_at: datetime | None = None
