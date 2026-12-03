"""Consultas del dominio water."""

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import Pump, PumpNode, WaterLevelReading


class WaterRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, item: object) -> None:
        self.session.add(item)

    def flush(self) -> None:
        self.session.flush()

    def save(self) -> None:
        self.session.commit()

    def get_pump(self, pump_id: uuid.UUID) -> Pump | None:
        return self.session.get(Pump, pump_id)

    def pumps_of(self, farm_ids: Sequence[uuid.UUID]) -> list[Pump]:
        """Las bombas de esas fincas, por nombre."""
        if not farm_ids:
            return []
        query = select(Pump).where(Pump.farm_id.in_(farm_ids)).order_by(Pump.name)
        return list(self.session.scalars(query))

    def find_pump(self, farm_id: uuid.UUID, name: str) -> Pump | None:
        query = select(Pump).where(Pump.farm_id == farm_id, Pump.name == name)
        return self.session.scalar(query)

    def node_ids_of(self, pump_id: uuid.UUID) -> list[uuid.UUID]:
        query = select(PumpNode.node_id).where(PumpNode.pump_id == pump_id)
        return list(self.session.scalars(query))

    def set_nodes(self, pump_id: uuid.UUID, node_ids: Sequence[uuid.UUID]) -> None:
        """Deja a `pump_id` con esos nodos: suelta los que tenía y quita los nuevos de la
        bomba que los regaba antes (un nodo tiene a lo sumo una bomba)."""
        self.session.execute(delete(PumpNode).where(PumpNode.pump_id == pump_id))
        if node_ids:
            self.session.execute(delete(PumpNode).where(PumpNode.node_id.in_(node_ids)))
        self.session.flush()
        # Sin repetidos: `node_id` es la llave de `pump_nodes`.
        for node_id in dict.fromkeys(node_ids):
            self.session.add(PumpNode(node_id=node_id, pump_id=pump_id))

    def latest_level(self, pump_id: uuid.UUID) -> WaterLevelReading | None:
        query = (
            select(WaterLevelReading)
            .where(WaterLevelReading.pump_id == pump_id)
            .order_by(WaterLevelReading.measured_at.desc())
            .limit(1)
        )
        return self.session.scalar(query)
