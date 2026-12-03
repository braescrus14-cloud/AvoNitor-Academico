"""Casos de uso de fincas, lotes, cultivos y el levantamiento de la finca (ADR 0012)."""

import uuid
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from . import features
from .features import InvalidFeatureError, Placed
from .models import Crop, Farm, FarmFeature, Plot
from .repository import FarmRepository
from .schemas import (
    CropCreate,
    CropRead,
    FarmCreate,
    FarmRead,
    FarmUpdate,
    FeatureCreate,
    FeatureRead,
    FeatureUpdate,
    PlotCreate,
    PlotRead,
    PlotUpdate,
)


class FarmNotFoundError(LookupError):
    """No existe una finca, un lote o un elemento del levantamiento con ese identificador."""


class DuplicateFarmError(ValueError):
    """Ya existe una finca con ese identificador público, un lote con ese nombre, el lindero
    de la finca o el contorno de ese lote."""


class FarmService:
    """Única puerta de entrada al dominio farms."""

    def __init__(self, session: Session) -> None:
        self.repository = FarmRepository(session)

    def list_farms(self) -> list[FarmRead]:
        return [FarmRead.model_validate(f) for f in self.repository.list_farms()]

    def get_farm(self, mqtt_farm_id: str) -> FarmRead:
        """Busca por el identificador público (`finca-uts`). Lanza `FarmNotFoundError`."""
        farm = self.repository.get_farm_by_public_id(mqtt_farm_id)
        if farm is None:
            raise FarmNotFoundError(f"No existe la finca {mqtt_farm_id!r}")
        return FarmRead.model_validate(farm)

    def create_farm(self, data: FarmCreate) -> FarmRead:
        if self.repository.get_farm_by_public_id(data.mqtt_farm_id) is not None:
            raise DuplicateFarmError(f"Ya existe la finca {data.mqtt_farm_id!r}")
        return FarmRead.model_validate(self.repository.add(Farm(**data.model_dump())))

    def update_farm(self, mqtt_farm_id: str, data: FarmUpdate) -> FarmRead:
        """Cambia el nombre, el municipio o la ubicación de la finca; lo que no venga queda
        igual. Lanza `FarmNotFoundError`."""
        farm = self.repository.get_farm_by_public_id(mqtt_farm_id)
        if farm is None:
            raise FarmNotFoundError(f"No existe la finca {mqtt_farm_id!r}")
        for field, value in data.model_dump(exclude_unset=True).items():
            # Un campo enviado como null no borra un dato obligatorio: se ignora.
            if value is not None:
                setattr(farm, field, value)
        self.repository.save()
        return FarmRead.model_validate(farm)

    def add_plot(self, mqtt_farm_id: str, data: PlotCreate) -> PlotRead:
        farm = self.get_farm(mqtt_farm_id)
        if self.repository.get_plot_by_name(farm.id, data.name) is not None:
            raise DuplicateFarmError(f"La finca {mqtt_farm_id!r} ya tiene el lote {data.name!r}")
        plot = Plot(farm_id=farm.id, **data.model_dump())
        return PlotRead.model_validate(self.repository.add(plot))

    def list_plots(self, mqtt_farm_id: str) -> list[PlotRead]:
        farm = self.get_farm(mqtt_farm_id)
        return [PlotRead.model_validate(p) for p in self.repository.list_plots(farm.id)]

    def get_plot(self, mqtt_farm_id: str, name: str) -> PlotRead:
        """Lote de una finca por su nombre («Lote norte»). Lanza `FarmNotFoundError`."""
        return PlotRead.model_validate(self._plot(self.get_farm(mqtt_farm_id), name))

    def update_plot(self, mqtt_farm_id: str, name: str, data: PlotUpdate) -> PlotRead:
        """Cambia el nombre o el área del lote `name`; lo que no venga queda igual. Lanza
        `FarmNotFoundError` y `DuplicateFarmError` si la finca ya tiene un lote con el nombre
        nuevo."""
        farm = self.get_farm(mqtt_farm_id)
        plot = self._plot(farm, name)
        changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        new_name = changes.get("name")
        renaming = new_name is not None and new_name != plot.name
        if renaming and self.repository.get_plot_by_name(farm.id, new_name) is not None:
            raise DuplicateFarmError(f"La finca {mqtt_farm_id!r} ya tiene el lote {new_name!r}")
        for field, value in changes.items():
            setattr(plot, field, value)
        self.repository.save()
        return PlotRead.model_validate(plot)

    def delete_plot(self, mqtt_farm_id: str, name: str) -> None:
        """Borra el lote `name` con sus cultivos. No revisa sus nodos: eso lo hace quien
        orquesta (`farm_setup.remove_plot`), porque farms no conoce devices. Lanza
        `FarmNotFoundError`."""
        farm = self.get_farm(mqtt_farm_id)
        self.repository.delete_plot(self._plot(farm, name))

    def add_crop(self, plot_id: uuid.UUID, data: CropCreate) -> CropRead:
        if self.repository.get_plot(plot_id) is None:
            raise FarmNotFoundError(f"No existe el lote {plot_id}")
        crop = Crop(plot_id=plot_id, **data.model_dump())
        return CropRead.model_validate(self.repository.add(crop))

    def list_crops(self, plot_id: uuid.UUID) -> list[CropRead]:
        return [CropRead.model_validate(c) for c in self.repository.list_crops(plot_id)]

    def plot_variety(self, plot_id: uuid.UUID) -> str | None:
        """Variedad del lote: la del cultivo sembrado más recientemente, o `None` si no tiene.

        Un lote resembrado guarda el cultivo nuevo sin borrar el anterior; el que cuenta es
        el más reciente.
        """
        crop = self.repository.latest_crop(plot_id)
        return None if crop is None else crop.variety

    def plot_belongs_to_farm(self, plot_id: uuid.UUID, farm_id: uuid.UUID) -> bool:
        """Lo usa devices antes de registrar un nodo: da un error claro en vez del de la FK."""
        plot = self.repository.get_plot(plot_id)
        return plot is not None and plot.farm_id == farm_id

    def _plot(self, farm: FarmRead, name: str) -> Plot:
        plot = self.repository.get_plot_by_name(farm.id, name)
        if plot is None:
            raise FarmNotFoundError(f"La finca {farm.mqtt_farm_id!r} no tiene el lote {name!r}")
        return plot

    def list_features(self, mqtt_farm_id: str) -> list[FeatureRead]:
        """Los elementos del levantamiento de la finca, con sus medidas y advertencias.
        Lanza `FarmNotFoundError`."""
        farm = self.get_farm(mqtt_farm_id)
        rows = self.repository.list_features(farm.id)
        names = self._plot_names(farm)
        return [_feature_read(row, rows, names) for row in rows]

    def add_feature(self, mqtt_farm_id: str, data: FeatureCreate) -> FeatureRead:
        """Guarda un elemento del levantamiento. El contorno de un lote actualiza su área.

        Lanza `FarmNotFoundError` (sin la finca, o sin el lote o el nodo en ella),
        `InvalidFeatureError` (forma o propiedades que no son de su tipo, o un nodo en algo que
        no es su sitio) y `DuplicateFarmError` (segundo lindero, segundo contorno del mismo
        lote o segundo sitio del mismo nodo).
        """
        farm = self.get_farm(mqtt_farm_id)
        shape, properties = features.validate_feature(data.kind, data.geometry, data.properties)
        plot = self._feature_plot(farm, data.kind, data.plot_id)
        plot_id = self._site_plot(farm, data.kind, data.node_id, data.plot_id)
        rows = self.repository.list_features(farm.id)
        self._check_one_site(rows, data.node_id)
        if data.kind == "boundary" and any(row.kind == "boundary" for row in rows):
            raise DuplicateFarmError(f"La finca {mqtt_farm_id!r} ya tiene lindero: edítelo")
        if data.kind == "plot" and any(
            row.kind == "plot" and row.plot_id == data.plot_id for row in rows
        ):
            raise DuplicateFarmError(f"El lote {plot.name!r} ya tiene contorno: edítelo")
        if plot is not None and data.kind == "plot":
            plot.area_ha = Decimal(str(features.stored_area_ha(shape)))
        feature = FarmFeature(
            **data.model_dump(exclude={"geometry", "properties", "plot_id"}),
            plot_id=plot_id,
            farm_id=farm.id,
            geometry=shape,
            properties=properties,
        )
        self.repository.add(feature)
        return _feature_read(feature, [*rows, feature], self._plot_names(farm))

    def update_feature(
        self, mqtt_farm_id: str, feature_id: uuid.UUID, data: FeatureUpdate
    ) -> FeatureRead:
        """Cambia la figura, el nombre, las propiedades, la precisión o el nodo de un sitio;
        lo que no venga queda igual. Lanza `FarmNotFoundError`, `InvalidFeatureError` y
        `DuplicateFarmError` (el nodo ya tiene otro sitio)."""
        farm = self.get_farm(mqtt_farm_id)
        feature = self._feature(farm, feature_id)
        changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
        if "node_id" in changes:
            feature.plot_id = self._site_plot(farm, feature.kind, changes["node_id"], None)
            others = [row for row in self.repository.list_features(farm.id) if row is not feature]
            self._check_one_site(others, changes["node_id"])
        shape, properties = features.validate_feature(
            feature.kind,
            changes.pop("geometry", feature.geometry),
            changes.pop("properties", feature.properties),
        )
        feature.geometry, feature.properties = shape, properties
        for field, value in changes.items():
            setattr(feature, field, value)
        if feature.kind == "plot" and feature.plot_id is not None:
            plot = self.repository.get_plot(feature.plot_id)
            if plot is not None:
                plot.area_ha = Decimal(str(features.stored_area_ha(shape)))
        self.repository.save_feature(feature)
        rows = self.repository.list_features(farm.id)
        return _feature_read(feature, rows, self._plot_names(farm))

    def delete_feature(self, mqtt_farm_id: str, feature_id: uuid.UUID) -> None:
        """Borra un elemento. El área de un lote queda la última calculada: sigue siendo la
        mejor que hay. Lanza `FarmNotFoundError`."""
        farm = self.get_farm(mqtt_farm_id)
        self.repository.delete(self._feature(farm, feature_id))

    def _feature(self, farm: FarmRead, feature_id: uuid.UUID) -> FarmFeature:
        feature = self.repository.get_feature(farm.id, feature_id)
        if feature is None:
            raise FarmNotFoundError(f"La finca {farm.mqtt_farm_id!r} no tiene el elemento")
        return feature

    def _feature_plot(self, farm: FarmRead, kind: str, plot_id: uuid.UUID | None) -> Plot | None:
        if kind == "plot" and plot_id is None:
            raise InvalidFeatureError("El contorno de un lote dice de qué lote es (plot_id)")
        if kind == "boundary" and plot_id is not None:
            raise InvalidFeatureError("El lindero es de la finca, no de un lote")
        if plot_id is None:
            return None
        plot = self.repository.get_plot(plot_id)
        if plot is None or plot.farm_id != farm.id:
            raise FarmNotFoundError(f"La finca {farm.mqtt_farm_id!r} no tiene ese lote")
        return plot

    def _site_plot(
        self,
        farm: FarmRead,
        kind: str,
        node_id: uuid.UUID | None,
        plot_id: uuid.UUID | None,
    ) -> uuid.UUID | None:
        """El lote del elemento: en el sitio de un nodo, el lote del nodo, para que la
        advertencia «Se sale del lote» diga si el sitio quedó fuera del lote de su nodo."""
        if node_id is None:
            return plot_id
        if kind != "node_site":
            raise InvalidFeatureError("Solo el sitio de un nodo dice qué nodo va ahí (node_id)")
        node = self.repository.get_node(farm.id, node_id)
        if node is None:
            raise FarmNotFoundError(f"La finca {farm.mqtt_farm_id!r} no tiene ese nodo")
        if plot_id is not None and plot_id != node.plot_id:
            raise InvalidFeatureError(
                f"El nodo {node.name!r} está en otro lote: su sitio va en el lote del nodo"
            )
        return node.plot_id

    @staticmethod
    def _check_one_site(rows: Sequence[FarmFeature], node_id: uuid.UUID | None) -> None:
        if node_id is not None and any(row.node_id == node_id for row in rows):
            raise DuplicateFarmError("Ese nodo ya tiene su sitio marcado: edítelo")

    def _plot_names(self, farm: FarmRead) -> dict[uuid.UUID, str]:
        return {plot.id: plot.name for plot in self.repository.list_plots(farm.id)}


def _feature_read(
    feature: FarmFeature, rows: Sequence[FarmFeature], plot_names: Mapping[uuid.UUID, str]
) -> FeatureRead:
    """El elemento con sus medidas y sus advertencias frente a los demás de la finca."""
    measured = features.measures(feature.kind, feature.geometry, feature.properties)
    notes = features.warnings_for(
        Placed(feature.id, feature.kind, feature.plot_id, feature.geometry),
        [
            Placed(row.id, row.kind, row.plot_id, row.geometry)
            for row in rows
            if row.id != feature.id
        ],
        plot_names,
    )
    return FeatureRead(
        **_columns(feature),
        area_ha=measured.area_ha,
        length_m=measured.length_m,
        tree_count=measured.tree_count,
        warnings=notes,
    )


def _columns(feature: FarmFeature) -> Mapping[str, Any]:
    return {
        column: getattr(feature, column)
        for column in (
            "id",
            "farm_id",
            "plot_id",
            "node_id",
            "kind",
            "name",
            "geometry",
            "properties",
            "accuracy_m",
            "captured_at",
            "created_at",
            "updated_at",
        )
    }
