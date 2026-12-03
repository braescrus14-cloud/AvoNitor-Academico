"""Casos de uso de nodos y su estado. Habla con farms solo a través de `FarmService`."""

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService
from avonitor_core.domains.telemetry.schemas import TelemetryReadingRead
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from . import hardware, kit
from .models import Node, NodeStatus, Sensor
from .repository import DeviceRepository
from .schemas import (
    KitComponentRead,
    KitItem,
    KitSensorRead,
    KitSpec,
    KitUpdate,
    LatestReading,
    NodeCreate,
    NodeHealth,
    NodeKitRead,
    NodeOverview,
    NodeRead,
    NodeStatusRead,
    NodeStatusUpdate,
    NodeUpdate,
)

# RF-08 (`docs/requisitos.md` §4): una lectura con más de 5 min se muestra desactualizada.
STALE_READING_AFTER = timedelta(minutes=5)
# Ventana de `readings_last_hour` y `packet_loss_pct` en Sistema › Sensores.
HEALTH_WINDOW = timedelta(hours=1)


class NodeNotFoundError(LookupError):
    """No existe un nodo con ese identificador."""


class InvalidNodeError(ValueError):
    """El nodo no se puede registrar: identificador repetido o lote de otra finca."""


class AmbiguousNodeError(LookupError):
    """Varias fincas tienen un nodo con ese identificador: hace falta decir cuál."""


class DeviceService:
    """Única puerta de entrada al dominio devices."""

    def __init__(self, session: Session) -> None:
        self.repository = DeviceRepository(session)
        self.farms = FarmService(session)
        self.telemetry = TelemetryService(session)

    def register_node(self, data: NodeCreate) -> NodeRead:
        if not self.farms.plot_belongs_to_farm(data.plot_id, data.farm_id):
            raise InvalidNodeError(f"El lote {data.plot_id} no es de la finca {data.farm_id}")
        if self.repository.get_node_by_public_id(data.farm_id, data.mqtt_node_id) is not None:
            raise InvalidNodeError(f"La finca ya tiene el nodo {data.mqtt_node_id!r}")
        return NodeRead.model_validate(self.repository.save(Node(**data.model_dump())))

    def update_node(self, node_id: uuid.UUID, data: NodeUpdate) -> NodeRead:
        """Cambia el nombre, el lote o la ubicación del nodo; lo que no venga queda igual.
        Lanza `NodeNotFoundError` y, si el lote es de otra finca, `InvalidNodeError`."""
        node = self.repository.get_node(node_id)
        if node is None:
            raise NodeNotFoundError(f"No existe el nodo {node_id}")
        if data.plot_id is not None and not self.farms.plot_belongs_to_farm(
            data.plot_id, node.farm_id
        ):
            raise InvalidNodeError(f"El lote {data.plot_id} no es de la finca del nodo")
        for field, value in data.model_dump(exclude_unset=True).items():
            # Un campo enviado como null no borra un dato: se ignora.
            if value is not None:
                setattr(node, field, value)
        return NodeRead.model_validate(self.repository.save(node))

    def get_node(self, node_id: uuid.UUID) -> NodeRead:
        """Lanza `NodeNotFoundError` si no existe."""
        node = self.repository.get_node(node_id)
        if node is None:
            raise NodeNotFoundError(f"No existe el nodo {node_id}")
        return NodeRead.model_validate(node)

    def active_nodes(self) -> list[NodeRead]:
        """Nodos activos de todas las fincas (los que analiza la recomendación programada)."""
        return [NodeRead.model_validate(n) for n in self.repository.list_active_nodes()]

    def nodes_of(self, farms: Sequence[FarmRead], online_only: bool = False) -> list[NodeRead]:
        """Nodos activos de esas fincas; con `online_only`, solo los que su último estado da en
        línea. Quien llama decide qué fincas ve el usuario (`AuthService.visible_farms`)."""
        nodes = []
        for farm in farms:
            for node in self.repository.list_nodes(farm.id):
                status = self.repository.get_status(node.id) if online_only else None
                if node.is_active and (not online_only or (status is not None and status.online)):
                    nodes.append(NodeRead.model_validate(node))
        return nodes

    def node_variety(self, node_id: uuid.UUID) -> str | None:
        """Variedad sembrada en el lote del nodo (`crops.variety`), o `None` sin cultivo.

        irrigation la necesita para el modelo y no puede leer farms (`dominios.md`).
        """
        return self.farms.plot_variety(self.get_node(node_id).plot_id)

    def list_nodes(self, mqtt_farm_id: str) -> list[NodeRead]:
        farm = self.farms.get_farm(mqtt_farm_id)
        return [NodeRead.model_validate(n) for n in self.repository.list_nodes(farm.id)]

    def resolve_node(self, mqtt_farm_id: str, mqtt_node_id: str) -> NodeRead:
        """Traduce el par público del tópico (`finca-uts`, `nodo-01`) al nodo con su UUID.

        Lo usan el ingestor y la API antes de llamar a telemetry, que solo recibe UUID
        (`dominios.md`, ciclo devices ↔ telemetry). Lanza `NodeNotFoundError` si la finca
        o el nodo no existen: un mensaje de un nodo desconocido no se guarda.
        """
        try:
            farm = self.farms.get_farm(mqtt_farm_id)
        except FarmNotFoundError as error:
            raise NodeNotFoundError(f"Nodo desconocido {mqtt_farm_id}/{mqtt_node_id}") from error
        node = self.repository.get_node_by_public_id(farm.id, mqtt_node_id)
        if node is None:
            raise NodeNotFoundError(f"Nodo desconocido {mqtt_farm_id}/{mqtt_node_id}")
        return NodeRead.model_validate(node)

    def find_node(self, farms: Sequence[FarmRead], mqtt_node_id: str) -> NodeRead:
        """Busca el nodo por su identificador público solo en esas fincas.

        `nodo-01` es único dentro de una finca, no entre fincas. Lanza `NodeNotFoundError`
        si no está y `AmbiguousNodeError` si está en más de una.
        """
        found = [
            node
            for farm in farms
            if (node := self.repository.get_node_by_public_id(farm.id, mqtt_node_id)) is not None
        ]
        if not found:
            raise NodeNotFoundError(f"No existe el nodo {mqtt_node_id!r}")
        if len(found) > 1:
            raise AmbiguousNodeError(f"Hay un nodo {mqtt_node_id!r} en varias fincas")
        return NodeRead.model_validate(found[0])

    def update_status(self, node_id: uuid.UUID, data: NodeStatusUpdate) -> NodeStatusRead:
        """Guarda el último estado del nodo.

        Los campos que el mensaje no trae conservan su valor anterior: el Last Will solo
        dice `online=false` y no debe borrar el firmware ni el estado de la válvula.
        """
        if self.repository.get_node(node_id) is None:
            raise NodeNotFoundError(f"No existe el nodo {node_id}")
        status = self.repository.get_status(node_id) or NodeStatus(node_id=node_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(status, field, value)
        return NodeStatusRead.model_validate(self.repository.save(status))

    def kit_catalog(self) -> list[KitComponentRead]:
        """Componentes que puede llevar un nodo, con sus especificaciones (`kit.py`)."""
        return [
            KitComponentRead(
                model=c.model,
                label=c.label,
                sensor_type=c.sensor_type,
                unit=c.unit,
                max_per_node=c.max_per_node,
                specs=[KitSpec(label=label, value=value) for label, value in c.specs],
            )
            for c in kit.CATALOG
        ]

    def node_kit(self, node_id: uuid.UUID) -> NodeKitRead:
        """Kit del nodo: los sensores activos registrados, en el orden del catálogo, o, si no
        hay, el de fábrica."""
        self.get_node(node_id)
        active = sorted(
            (s for s in self.repository.sensors_of(node_id) if s.is_active),
            # En el orden del catálogo, como el kit de fábrica; un modelo que ya no está, al final.
            key=lambda s: (kit.CATALOG_ORDER.get(s.model or "", len(kit.CATALOG)), s.sensor_key),
        )
        if not active:
            items = list(kit.DEFAULT_KIT)
            planned = kit.plan_kit(items)
            sensors = [_kit_sensor(key, c.model, c.label, c.unit) for key, c in planned]
            return _node_kit(node_id, False, items, sensors)
        sensors = []
        for sensor in active:
            component = kit.BY_MODEL.get(sensor.model or "")
            label = component.label if component else sensor.sensor_type
            sensors.append(_kit_sensor(sensor.sensor_key, sensor.model or "", label, sensor.unit))
        items = kit.items_of([sensor.model or "" for sensor in active])
        return _node_kit(node_id, True, items, sensors)

    def set_kit(self, node_id: uuid.UUID, data: KitUpdate) -> NodeKitRead:
        """Reemplaza el kit del nodo. Los sensores que salen quedan inactivos (no se borran:
        pueden tener estado guardado). Lanza `kit.InvalidKitError` si el kit no es válido."""
        self.get_node(node_id)
        planned = kit.plan_kit([(item.model, item.count) for item in data.items])
        existing = {sensor.sensor_key: sensor for sensor in self.repository.sensors_of(node_id)}
        wanted = {key for key, _ in planned}
        changed = []
        for key, component in planned:
            sensor = existing.get(key) or Sensor(node_id=node_id, sensor_key=key)
            sensor.sensor_type = component.sensor_type
            sensor.model = component.model
            sensor.unit = component.unit
            sensor.is_active = True
            changed.append(sensor)
        for key, sensor in existing.items():
            if key not in wanted and sensor.is_active:
                sensor.is_active = False
                changed.append(sensor)
        self.repository.save_all(changed)
        return self.node_kit(node_id)

    def get_status(self, node_id: uuid.UUID) -> NodeStatusRead | None:
        status = self.repository.get_status(node_id)
        return None if status is None else NodeStatusRead.model_validate(status)

    def node_overviews(self, farms: Sequence[FarmRead], now: datetime) -> list[NodeOverview]:
        """Nodos activos de esas fincas con su último estado y su última lectura.

        Quien llama decide qué fincas puede ver el usuario (`AuthService.visible_farms`).
        """
        overviews = []
        for farm in farms:
            lots = {plot.id: plot.name for plot in self.farms.list_plots(farm.mqtt_farm_id)}
            for node in self.repository.list_nodes(farm.id):
                if node.is_active:
                    overviews.append(self._overview(node, farm, lots[node.plot_id], now))
        return overviews

    def node_health(self, farms: Sequence[FarmRead], now: datetime) -> list[NodeHealth]:
        """Salud de los nodos activos de esas fincas: lecturas y pérdida de la última hora y
        estado de cada sensor y actuador (`hardware.py`). Quien llama decide qué fincas ve."""
        since = now - HEALTH_WINDOW
        health = []
        for farm in farms:
            for node in self.repository.list_nodes(farm.id):
                if not node.is_active:
                    continue
                overview = self._overview(node, farm, lot="", now=now)
                loss = self.telemetry.packet_loss(node.id, since)
                health.append(
                    NodeHealth(
                        node_id=overview.node_id,
                        name=overview.name,
                        online=overview.online,
                        last_seen_at=overview.last_seen_at,
                        readings_last_hour=self.telemetry.count_readings(node.id, since),
                        expected_readings_per_hour=hardware.EXPECTED_READINGS_PER_HOUR,
                        packet_loss_pct=loss.loss_pct,
                        rssi_dbm=overview.rssi_dbm,
                        sensors=hardware.sensor_health(overview.online, overview.latest_reading),
                        actuators=hardware.actuator_health(overview.online),
                    )
                )
        return health

    def _overview(self, node: Node, farm: FarmRead, lot: str, now: datetime) -> NodeOverview:
        status = self.repository.get_status(node.id)
        latest = next(iter(self.telemetry.latest_readings(node.id, limit=1)), None)
        online = status is not None and status.online
        # `last_seen_at` sale de lo último que llegó del nodo (`modelo-datos.md`, node_status).
        # El Last Will lo publica el broker cuando el nodo ya no está, así que no cuenta.
        seen = [as_utc(latest.received_at)] if latest is not None else []
        if online:
            seen.append(as_utc(status.received_at))
        return NodeOverview(
            node_id=node.mqtt_node_id,
            farm_id=farm.mqtt_farm_id,
            name=node.name,
            lot=lot,
            latitude=as_float(node.latitude),
            longitude=as_float(node.longitude),
            online=online,
            last_seen_at=max(seen, default=None),
            firmware_version=status.firmware_version if status is not None else None,
            valve_open=status.valve_open if status is not None else None,
            rssi_dbm=latest.rssi_dbm if latest is not None else None,
            latest_reading=None if latest is None else _latest_reading(latest, now),
        )


def _latest_reading(reading: TelemetryReadingRead, now: datetime) -> LatestReading:
    observed_at = as_utc(reading.observed_at)
    return LatestReading(
        ts=observed_at,
        stale=now - observed_at > STALE_READING_AFTER,
        soil_moisture_pct=as_float(reading.soil_moisture_pct),
        air_temperature_c=as_float(reading.air_temperature_c),
        air_humidity_pct=as_float(reading.air_humidity_pct),
        light_detected=reading.light_detected,
        sensors=reading.sensors,
    )


def _kit_sensor(key: str, model: str, label: str, unit: str) -> KitSensorRead:
    return KitSensorRead(key=key, model=model, label=label, unit=unit)


def _node_kit(
    node_id: uuid.UUID, defined: bool, items: list[tuple[str, int]], sensors: list[KitSensorRead]
) -> NodeKitRead:
    return NodeKitRead(
        node_id=node_id,
        defined=defined,
        items=[KitItem(model=model, count=count) for model, count in items],
        sensors=sensors,
    )
