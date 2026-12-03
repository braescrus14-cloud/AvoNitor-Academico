"""Consultas del dominio farms."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from avonitor_core.domains.devices.models import Node

from .models import Crop, Farm, FarmFeature, Plot


class FarmRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_farms(self) -> list[Farm]:
        return list(self.session.scalars(select(Farm).order_by(Farm.name)))

    def get_farm_by_public_id(self, mqtt_farm_id: str) -> Farm | None:
        return self.session.scalar(select(Farm).where(Farm.mqtt_farm_id == mqtt_farm_id))

    def get_plot(self, plot_id: uuid.UUID) -> Plot | None:
        return self.session.get(Plot, plot_id)

    def get_plot_by_name(self, farm_id: uuid.UUID, name: str) -> Plot | None:
        return self.session.scalar(select(Plot).where(Plot.farm_id == farm_id, Plot.name == name))

    def list_plots(self, farm_id: uuid.UUID) -> list[Plot]:
        return list(self.session.scalars(select(Plot).where(Plot.farm_id == farm_id)))

    def list_crops(self, plot_id: uuid.UUID) -> list[Crop]:
        return list(self.session.scalars(select(Crop).where(Crop.plot_id == plot_id)))

    def latest_crop(self, plot_id: uuid.UUID) -> Crop | None:
        """El cultivo sembrado más recientemente; sin fecha de siembra, el último registrado."""
        query = (
            select(Crop)
            .where(Crop.plot_id == plot_id)
            .order_by(Crop.planted_at.desc().nulls_last(), Crop.created_at.desc())
            .limit(1)
        )
        return self.session.scalar(query)

    def list_features(self, farm_id: uuid.UUID) -> list[FarmFeature]:
        query = (
            select(FarmFeature)
            .where(FarmFeature.farm_id == farm_id)
            .order_by(FarmFeature.kind, FarmFeature.created_at)
        )
        return list(self.session.scalars(query))

    def get_feature(self, farm_id: uuid.UUID, feature_id: uuid.UUID) -> FarmFeature | None:
        query = select(FarmFeature).where(
            FarmFeature.farm_id == farm_id, FarmFeature.id == feature_id
        )
        return self.session.scalar(query)

    def get_node(self, farm_id: uuid.UUID, node_id: uuid.UUID) -> Node | None:
        """El nodo de la finca, retirado o no: un sitio puede ser de un nodo retirado."""
        return self.session.scalar(select(Node).where(Node.farm_id == farm_id, Node.id == node_id))

    def save_feature(self, entity: FarmFeature) -> None:
        """Guarda los cambios hechos a un elemento ya cargado y lo recarga."""
        self.session.commit()
        self.session.refresh(entity)

    def delete(self, entity: FarmFeature) -> None:
        self.session.delete(entity)
        self.session.commit()

    def add(self, entity: Farm | Plot | Crop | FarmFeature) -> Farm | Plot | Crop | FarmFeature:
        self.session.add(entity)
        self.session.commit()
        self.session.refresh(entity)
        return entity

    def delete_plot(self, plot: Plot) -> None:
        """Borra el lote con sus cultivos, en la misma transacción."""
        self.session.execute(delete(Crop).where(Crop.plot_id == plot.id))
        self.session.delete(plot)
        self.session.commit()

    def save(self) -> None:
        self.session.commit()
