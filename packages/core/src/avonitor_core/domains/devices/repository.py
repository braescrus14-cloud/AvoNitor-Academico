"""Consultas del dominio devices."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Node, NodeStatus, Sensor


class DeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_node(self, node_id: uuid.UUID) -> Node | None:
        return self.session.get(Node, node_id)

    def get_node_by_public_id(self, farm_id: uuid.UUID, mqtt_node_id: str) -> Node | None:
        return self.session.scalar(
            select(Node).where(Node.farm_id == farm_id, Node.mqtt_node_id == mqtt_node_id)
        )

    def list_nodes(self, farm_id: uuid.UUID) -> list[Node]:
        query = select(Node).where(Node.farm_id == farm_id).order_by(Node.mqtt_node_id)
        return list(self.session.scalars(query))

    def list_active_nodes(self) -> list[Node]:
        query = select(Node).where(Node.is_active).order_by(Node.farm_id, Node.mqtt_node_id)
        return list(self.session.scalars(query))

    def get_status(self, node_id: uuid.UUID) -> NodeStatus | None:
        return self.session.get(NodeStatus, node_id)

    def sensors_of(self, node_id: uuid.UUID) -> list[Sensor]:
        """Todos los sensores registrados del nodo, activos o no, por clave."""
        statement = select(Sensor).where(Sensor.node_id == node_id).order_by(Sensor.sensor_key)
        return list(self.session.scalars(statement))

    def save(self, entity: Node | NodeStatus | Sensor) -> Node | NodeStatus | Sensor:
        self.session.add(entity)
        self.session.commit()
        self.session.refresh(entity)
        return entity

    def save_all(self, entities: list[Sensor]) -> None:
        """Guarda varios en una sola transacción: el kit cambia entero o no cambia."""
        self.session.add_all(entities)
        self.session.commit()
