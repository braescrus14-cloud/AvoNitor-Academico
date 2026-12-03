"""Entradas y salidas del dominio devices."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from avonitor_core.db import BIGINT_MAX
from avonitor_core.domains.farms.schemas import PUBLIC_ID_PATTERN

# PostgreSQL no acepta el carácter NUL en un texto.
NO_NUL_PATTERN = r"^[^\x00]*$"


class NodeCreate(BaseModel):
    """Alta de un nodo. La finca y el lote llegan ya resueltos a UUID."""

    farm_id: uuid.UUID
    plot_id: uuid.UUID
    mqtt_node_id: str = Field(max_length=40, pattern=PUBLIC_ID_PATTERN)
    name: str = Field(min_length=1, max_length=100)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, decimal_places=6)

    @model_validator(mode="after")
    def coordinates_together(self) -> Self:
        """Un nodo tiene las dos coordenadas o ninguna (`modelo-datos.md`, tabla nodes)."""
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("La latitud y la longitud del nodo van juntas o ninguna")
        return self


class NodeUpdate(BaseModel):
    """Cambios a un nodo; lo que no venga no cambia. El identificador del tópico
    (`mqtt_node_id`) no se cambia: es el que tiene configurado el nodo en su portal."""

    model_config = ConfigDict(extra="forbid")

    plot_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, decimal_places=6)

    @model_validator(mode="after")
    def coordinates_together(self) -> Self:
        """Las coordenadas se cambian juntas, como en el alta (`NodeCreate`)."""
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("La latitud y la longitud del nodo van juntas o ninguna")
        return self


class NodeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    farm_id: uuid.UUID
    plot_id: uuid.UUID
    mqtt_node_id: str
    name: str
    latitude: Decimal | None
    longitude: Decimal | None
    is_active: bool


class LatestReading(BaseModel):
    """Última `telemetry.v2` del nodo, como la pinta la web. Una variable es `None` si su
    sensor falló en esa lectura."""

    ts: datetime
    stale: bool
    soil_moisture_pct: float | None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: bool | None
    sensors: dict[str, float] | None


class NodeOverview(BaseModel):
    """Un nodo con su registro, su último estado y su última lectura (`GET /devices`).

    `node_id` y `farm_id` son los identificadores públicos del tópico, no los UUID.
    """

    node_id: str
    farm_id: str
    name: str
    lot: str
    latitude: float | None
    longitude: float | None
    online: bool
    last_seen_at: datetime | None
    firmware_version: str | None
    valve_open: bool | None
    rssi_dbm: int | None
    latest_reading: LatestReading | None


class NodeStatusUpdate(BaseModel):
    """Mensaje `node-status.v1` ya validado. El Last Will solo trae `online=false`."""

    online: bool
    firmware_version: str | None = Field(default=None, max_length=50, pattern=NO_NUL_PATTERN)
    uptime_s: int | None = Field(default=None, ge=0, le=BIGINT_MAX)
    valve_open: bool | None = None
    observed_at: datetime | None = None
    received_at: datetime


class NodeStatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    node_id: uuid.UUID
    online: bool
    firmware_version: str | None
    uptime_s: int | None
    valve_open: bool | None
    observed_at: datetime | None
    received_at: datetime


HealthStatus = Literal["ok", "no_data", "offline", "planned"]


class SensorHealth(BaseModel):
    """Salud de un sensor del nodo. `value` es su último valor, o `None` si no mide una
    cantidad (la LDR) o nunca envió."""

    key: str
    label: str
    model: str
    value: float | None
    unit: str | None
    status: HealthStatus


class ActuatorHealth(BaseModel):
    key: str
    label: str
    status: HealthStatus


class NodeHealth(BaseModel):
    """Salud de un nodo para Sistema › Sensores (`GET /system/sensors`).

    `packet_loss_pct` sale de los huecos de `seq` de la última hora y es `None` si en esa hora
    no llegó ninguna lectura con `seq`.
    """

    node_id: str
    name: str
    online: bool
    last_seen_at: datetime | None
    readings_last_hour: int
    expected_readings_per_hour: int
    packet_loss_pct: float | None
    rssi_dbm: int | None
    sensors: list[SensorHealth]
    actuators: list[ActuatorHealth]


class KitSpec(BaseModel):
    """Una especificación de un componente: nombre y valor ya redactados."""

    label: str
    value: str


class KitComponentRead(BaseModel):
    """Un componente del catálogo con sus especificaciones."""

    model: str
    label: str
    sensor_type: str
    unit: str
    max_per_node: int
    specs: list[KitSpec]


class KitItem(BaseModel):
    """Cuántas unidades de un modelo del catálogo lleva el nodo."""

    model_config = ConfigDict(extra="forbid")

    model: str = Field(min_length=1, max_length=80)
    count: int = Field(ge=1, le=10)


class KitUpdate(BaseModel):
    """Kit nuevo de un nodo: reemplaza al anterior. Un modelo aparece una sola vez."""

    model_config = ConfigDict(extra="forbid")

    items: list[KitItem] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def models_once(self) -> Self:
        models = [item.model for item in self.items]
        if len(models) != len(set(models)):
            raise ValueError("Cada modelo va una sola vez; use count para varias unidades")
        return self


class KitSensorRead(BaseModel):
    """Un sensor instalado en el nodo, con la clave con que se identifica."""

    key: str
    model: str
    label: str
    unit: str


class NodeKitRead(BaseModel):
    """Kit de un nodo. `defined` es falso mientras se usa el kit de fábrica del firmware."""

    node_id: uuid.UUID
    defined: bool
    items: list[KitItem]
    sensors: list[KitSensorRead]


class ConnectionCodeRead(BaseModel):
    """Lo que se necesita para conectar un nodo (ADR 0014). `password` es nueva en cada pedido
    y no se guarda: se escribe una vez en el broker y viaja dentro de `code` al portal."""

    node_id: str
    farm_id: str
    username: str
    password: str
    broker_host: str
    broker_port: int
    tls: bool
    code: str
    prepared_at: datetime


ConnectionStepStatus = Literal["ok", "waiting", "problem"]


class ConnectionStep(BaseModel):
    """Un paso de la prueba de conexión, con lo que se ve y qué hacer si no está bien."""

    key: Literal["server", "reading", "sensors", "signal"]
    label: str
    status: ConnectionStepStatus
    detail: str


class ConnectionCheck(BaseModel):
    """Prueba en vivo de un nodo recién configurado. `status` es `ok` si todos los pasos lo
    están, `problem` si alguno falló y `waiting` mientras falte algo por llegar."""

    node_id: str
    status: ConnectionStepStatus
    steps: list[ConnectionStep]
    last_seen_at: datetime | None
    rssi_dbm: int | None
