"""Mensajes MQTT que recibe el ingestor, escritos igual que `contracts/schemas/`.

Se validan con Pydantic, sin `jsonschema`, para no sumar una dependencia ni copiar
`contracts/` a la imagen. `tests/test_messages.py` compara estos modelos con los JSON del
contrato: si alguien cambia uno sin el otro, la prueba falla.
"""

import uuid
from typing import Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

# `node_id` del cuerpo del mensaje, como en `telemetry.v2.json`.
NODE_ID_PATTERN = r"^[a-z0-9-]{3,40}$"

# Errores de Pydantic que significan «valor fuera del rango del contrato».
RANGE_ERROR_TYPES = frozenset({"greater_than_equal", "less_than_equal"})


class ContractModel(BaseModel):
    # `strict` evita que "38.5" o 1 pasen como número o booleano: el contrato pide el tipo.
    # NaN, Infinity y 1e400 no son números de JSON: sin `allow_inf_nan` pasarían una batería
    # infinita o un sensor NaN, que la base no puede guardar.
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class TelemetryReadings(ContractModel):
    soil_moisture_pct: float | None = Field(default=None, ge=0, le=100)
    soil_adc_raw: int | None = Field(default=None, ge=0, le=4095)
    air_temperature_c: float | None = Field(default=None, ge=-20, le=60)
    air_humidity_pct: float | None = Field(default=None, ge=0, le=100)
    light_detected: bool | None = None


class TelemetryV2(ContractModel):
    """`telemetry.v2.json`."""

    schema_: Literal["telemetry.v2"] = Field(alias="schema")
    node_id: str = Field(pattern=NODE_ID_PATTERN)
    ts: AwareDatetime
    seq: int | None = Field(default=None, ge=0)
    readings: TelemetryReadings
    sensors: dict[str, float] | None = None
    battery_v: float | None = Field(default=None, ge=0)
    rssi_dbm: int | None = None


class NodeStatusV1(ContractModel):
    """`node-status.v1.json`. El Last Will solo trae `schema` y `online=false`."""

    model_config = ConfigDict(extra="ignore", strict=True)

    schema_: Literal["node-status.v1"] = Field(alias="schema")
    online: bool
    firmware_version: str | None = None
    uptime_s: int | None = Field(default=None, ge=0)
    valve_open: bool | None = None
    ts: AwareDatetime | None = None


class IrrigationCommandV1(ContractModel):
    """`irrigation-command.v1.json`: la orden que publica el ingestor y el ack del nodo.

    `status` y `detail` solo vienen en el ack; `duration_s` es obligatorio con `start`.
    """

    schema_: Literal["irrigation-command.v1"] = Field(alias="schema")
    command_id: uuid.UUID
    action: Literal["start", "stop"]
    duration_s: int | None = Field(default=None, ge=1, le=3600)
    origin: Literal["manual", "automatic", "schedule"] | None = None
    issued_at: AwareDatetime | None = None
    status: Literal["accepted", "rejected", "completed"] | None = None
    detail: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def start_has_duration(self) -> Self:
        """El `if/then` del contrato: un `start` sin duración no tendría fin."""
        if self.action == "start" and self.duration_s is None:
            raise ValueError("Una orden start necesita duration_s")
        return self
