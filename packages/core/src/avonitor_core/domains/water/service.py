"""Casos de uso del dominio water: bombas, sus nodos, el agua de su fuente y su histórico.

Los litros salen de las órdenes de riego (`IrrigationService.water_rows`): son los que estimó
el core con el caudal de cada nodo, hasta que haya caudalímetro.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from . import levels
from .models import Pump, WaterLevelReading
from .repository import WaterRepository
from .schemas import (
    MAX_HISTORY_DAYS,
    PumpCreate,
    PumpRead,
    PumpUpdate,
    PumpWaterHistory,
    WaterDay,
    WaterLevel,
    WaterLevelCreate,
)

# Una medición con la hora del celular un poco adelantada no es un error.
FUTURE_TOLERANCE = timedelta(minutes=5)


class PumpNotFoundError(LookupError):
    pass


class DuplicatePumpError(ValueError):
    pass


class InvalidPumpError(ValueError):
    pass


class WaterService:
    """Única puerta de entrada al dominio water."""

    def __init__(self, session: Session) -> None:
        self.repository = WaterRepository(session)
        # Los otros dominios se leen por su servicio (`dominios.md`: water → irrigation,
        # devices).
        self.devices = DeviceService(session)
        self.irrigation = IrrigationService(session)

    def pumps_of(self, farm_ids: Sequence[uuid.UUID], now: datetime) -> list[PumpRead]:
        """Las bombas de esas fincas, por nombre, con su agua al momento `now`."""
        return [self._read(pump, now) for pump in self.repository.pumps_of(farm_ids)]

    def get_pump(self, pump_id: uuid.UUID, now: datetime) -> PumpRead:
        """Lanza `PumpNotFoundError` si no existe."""
        return self._read(self._pump(pump_id), now)

    def create_pump(self, farm_id: uuid.UUID, data: PumpCreate, now: datetime) -> PumpRead:
        """Crea la bomba en la finca. Lanza `DuplicatePumpError` si ya hay una con ese nombre
        e `InvalidPumpError` si un nodo no es de la finca."""
        if self.repository.find_pump(farm_id, data.name) is not None:
            raise DuplicatePumpError(f"Ya hay una bomba llamada {data.name!r} en la finca")
        self._check_nodes(farm_id, data.node_ids)
        pump = Pump(
            farm_id=farm_id,
            **{
                name: _decimal(value)
                for name, value in data.model_dump(exclude={"node_ids"}).items()
            },
        )
        self.repository.add(pump)
        self.repository.flush()
        self.repository.set_nodes(pump.id, data.node_ids)
        self.repository.save()
        return self._read(pump, now)

    def update_pump(self, pump_id: uuid.UUID, data: PumpUpdate, now: datetime) -> PumpRead:
        """Cambia solo lo enviado. Lanza `PumpNotFoundError`, `DuplicatePumpError` o
        `InvalidPumpError` (un nodo de otra finca, o capacidad en una bomba de la red)."""
        pump = self._pump(pump_id)
        changes = data.changes()
        renamed = "name" in changes and changes["name"] != pump.name
        if renamed and self.repository.find_pump(pump.farm_id, changes["name"]) is not None:
            raise DuplicatePumpError(f"Ya hay una bomba llamada {changes['name']!r}")
        if pump.source_kind == "network" and changes.get("source_capacity_l") is not None:
            raise InvalidPumpError("Una bomba de la red no lleva capacidad de la fuente")
        for name, value in changes.items():
            setattr(pump, name, _decimal(value))
        if data.node_ids is not None:
            self._check_nodes(pump.farm_id, data.node_ids)
            self.repository.set_nodes(pump.id, data.node_ids)
        self.repository.save()
        return self._read(pump, now)

    def record_level(
        self,
        pump_id: uuid.UUID,
        data: WaterLevelCreate,
        recorded_by: uuid.UUID,
        now: datetime,
    ) -> PumpRead:
        """Guarda una medición del agua de la fuente. Lanza `InvalidPumpError` si la bomba es
        de la red, si la medición pasa la capacidad o si es de una hora que aún no llega."""
        pump = self._pump(pump_id)
        if pump.source_kind == "network":
            raise InvalidPumpError("La red no tiene nivel que medir")
        capacity = as_float(pump.source_capacity_l)
        if capacity is not None and data.level_l > capacity:
            raise InvalidPumpError(
                f"La medición ({data.level_l:g} L) pasa la capacidad de la fuente ({capacity:g} L)"
            )
        if as_utc(data.measured_at) > as_utc(now) + FUTURE_TOLERANCE:
            raise InvalidPumpError("La medición es de una hora que aún no llega")
        self.repository.add(
            WaterLevelReading(
                pump_id=pump.id,
                level_l=_decimal(data.level_l),
                measured_at=as_utc(data.measured_at),
                recorded_by=recorded_by,
            )
        )
        self.repository.save()
        return self._read(pump, now)

    def water_history(self, pump_id: uuid.UUID, days: int, now: datetime) -> PumpWaterHistory:
        """Litros por día de los últimos `days` días de la finca, hoy incluido."""
        if not 1 <= days <= MAX_HISTORY_DAYS:
            raise InvalidPumpError(f"Se pueden pedir de 1 a {MAX_HISTORY_DAYS} días")
        pump = self._pump(pump_id)
        today = levels.local_day(as_utc(now))
        dates = [today - timedelta(days=offset) for offset in range(days - 1, -1, -1)]
        rows = self.irrigation.water_rows(
            self.repository.node_ids_of(pump.id), levels.day_start(dates[0])
        )
        liters = levels.liters_by_day(rows, dates)
        return PumpWaterHistory(
            pump_id=pump.id,
            days=[
                WaterDay(day=day, water_l=value) for day, value in zip(dates, liters, strict=True)
            ],
            total_l=round(sum(liters), 1),
        )

    def _pump(self, pump_id: uuid.UUID) -> Pump:
        pump = self.repository.get_pump(pump_id)
        if pump is None:
            raise PumpNotFoundError(f"No existe la bomba {pump_id}")
        return pump

    def _check_nodes(self, farm_id: uuid.UUID, node_ids: Sequence[uuid.UUID]) -> None:
        for node_id in node_ids:
            if self.devices.get_node(node_id).farm_id != farm_id:
                raise InvalidPumpError(f"El nodo {node_id} no es de la finca de la bomba")

    def _read(self, pump: Pump, now: datetime) -> PumpRead:
        node_ids = self.repository.node_ids_of(pump.id)
        created_at = as_utc(pump.created_at)
        today_start = levels.day_start(levels.local_day(as_utc(now)))
        reading = self.repository.latest_level(pump.id)
        measured_at = None if reading is None else as_utc(reading.measured_at)
        # Una sola consulta desde lo más viejo que se necesita: hoy, el alta o la medición.
        since = min(m for m in (created_at, today_start, measured_at) if m is not None)
        rows = self.irrigation.water_rows(node_ids, since)

        def liters_from(start: datetime) -> float:
            return round(sum(liters for issued_at, liters in rows if issued_at >= start), 1)

        level = None
        if reading is not None and measured_at is not None:
            used = liters_from(measured_at)
            available = levels.available_l(float(reading.level_l), used)
            level = WaterLevel(
                measured_l=float(reading.level_l),
                measured_at=measured_at,
                used_since_l=used,
                available_l=round(available, 1),
                available_pct=levels.available_pct(available, as_float(pump.source_capacity_l)),
            )
        return PumpRead(
            id=pump.id,
            farm_id=pump.farm_id,
            name=pump.name,
            source_kind=pump.source_kind,
            source_capacity_l=as_float(pump.source_capacity_l),
            max_flow_lpm=as_float(pump.max_flow_lpm),
            node_ids=node_ids,
            level=level,
            water_today_l=liters_from(today_start),
            water_total_l=liters_from(created_at),
        )


def _decimal(value: object) -> object:
    """Las columnas NUMERIC reciben Decimal por texto, sin el error binario del float."""
    return Decimal(str(value)) if isinstance(value, float) else value
