"""Levantamiento de una finca (ADR 0012): lindero, contorno de los lotes, tuberías, válvulas,
hileras y sitios de nodo marcados con el GPS del celular.

Lo ve quien ve la finca; lo marca, cambia y borra un `admin` o un `technician` [PROVISIONAL].
Las reglas (qué figura lleva cada tipo, el área, las advertencias) están en el core
(`FarmService`). Aquí los lotes van por su nombre y los nodos por su identificador público
(`nodo-01`), como en el resto de la API, y se traducen a su id.

Va aparte de `farms.py` porque es su propio recurso y para que ese archivo no pase de ~300
líneas; es el mismo dominio y la misma etiqueta.
"""

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from avonitor_api.deps import CurrentUser, MaintainerUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.service import DeviceService, NodeNotFoundError
from avonitor_core.domains.farms.features import FEATURE_KINDS, InvalidFeatureError
from avonitor_core.domains.farms.schemas import (
    PUBLIC_ID_PATTERN,
    FeatureCreate,
    FeatureRead,
    FeatureUpdate,
)
from avonitor_core.domains.farms.service import DuplicateFarmError, FarmNotFoundError, FarmService

router = APIRouter(prefix="/farms", tags=["farms"])

# Mismo tope que `farm_features.accuracy_m` (NUMERIC(6,2)).
MAX_ACCURACY_M = 9999.99


class FeatureResponse(BaseModel):
    """Un elemento con lo que se calcula de él. `plot` es el nombre del lote (`null` si es de
    toda la finca); `node`, el nodo que va en un sitio de nodo; `warnings`, lo que parece un
    error de captura (no impide guardar)."""

    id: uuid.UUID
    kind: str
    name: str | None
    plot: str | None
    node: str | None
    geometry: dict[str, Any]
    properties: dict[str, Any]
    accuracy_m: float | None
    captured_at: datetime | None
    updated_at: datetime
    area_ha: float | None
    length_m: float | None
    tree_count: int | None
    warnings: list[str]

    @classmethod
    def from_core(cls, feature: FeatureRead, names: "Names") -> "FeatureResponse":
        data = feature.model_dump(include=set(cls.model_fields) - {"plot", "node", "accuracy_m"})
        return cls(
            **data,
            plot=names.plots.get(feature.plot_id) if feature.plot_id else None,
            node=names.nodes.get(feature.node_id) if feature.node_id else None,
            accuracy_m=None if feature.accuracy_m is None else float(feature.accuracy_m),
        )


class NewFeature(BaseModel):
    """Un elemento nuevo. `geometry` es GeoJSON (`Point`, `LineString` o `Polygon`) en
    `[longitud, latitud]`; `plot` es obligatorio en el contorno de un lote (`kind: plot`);
    `node` solo va en un sitio de nodo (`kind: node_site`), que queda en el lote del nodo."""

    model_config = ConfigDict(extra="forbid")

    kind: str = Field(json_schema_extra={"enum": list(FEATURE_KINDS)})
    geometry: dict[str, Any]
    name: str | None = Field(default=None, min_length=1, max_length=100)
    plot: str | None = Field(default=None, min_length=1, max_length=100)
    node: str | None = Field(default=None, max_length=40, pattern=PUBLIC_ID_PATTERN)
    properties: dict[str, Any] = Field(default_factory=dict)
    accuracy_m: float | None = Field(default=None, ge=0, le=MAX_ACCURACY_M)
    captured_at: AwareDatetime | None = None


class FeatureChanges(BaseModel):
    """Lo que cambia de un elemento; lo que no venga queda igual. El tipo y el lote no se
    cambian: se borra y se marca de nuevo. `node` pone otro nodo en un sitio de nodo."""

    model_config = ConfigDict(extra="forbid")

    geometry: dict[str, Any] | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    node: str | None = Field(default=None, max_length=40, pattern=PUBLIC_ID_PATTERN)
    properties: dict[str, Any] | None = None
    accuracy_m: float | None = Field(default=None, ge=0, le=MAX_ACCURACY_M)
    captured_at: AwareDatetime | None = None


@router.get(
    "/{farm_id}/features",
    response_model=list[FeatureResponse],
    summary="Levantamiento de una finca",
    responses=errors(401, 403, 404),
)
def list_features(farm_id: str, user: CurrentUser, session: SessionDep) -> list[FeatureResponse]:
    """Los elementos marcados en la finca con sus medidas. 404 si no existe o no la ve."""
    try:
        [farm] = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    farms = FarmService(session)
    names = Names.of(session, farm.mqtt_farm_id)
    return [FeatureResponse.from_core(f, names) for f in farms.list_features(farm.mqtt_farm_id)]


@router.post(
    "/{farm_id}/features",
    response_model=FeatureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Marcar un elemento de la finca",
    responses=errors(401, 403, 404, 409),
)
def create_feature(
    farm_id: str, body: NewFeature, _: MaintainerUser, session: SessionDep
) -> FeatureResponse:
    """404 sin la finca, el lote o el nodo; 409 si ya tiene lindero, el lote ya tiene contorno o
    el nodo ya tiene sitio; 422 si la figura no es válida o no es la de su tipo, o si el nodo va
    en algo que no es su sitio."""
    farms = FarmService(session)
    try:
        plot_id = farms.get_plot(farm_id, body.plot).id if body.plot else None
        node_id = _node_id(session, farm_id, body.node)
        data = FeatureCreate(
            plot_id=plot_id, node_id=node_id, **body.model_dump(exclude={"plot", "node"})
        )
        feature = farms.add_feature(farm_id, data)
    except (FarmNotFoundError, NodeNotFoundError) as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except DuplicateFarmError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except InvalidFeatureError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return FeatureResponse.from_core(feature, Names.of(session, farm_id))


@router.patch(
    "/{farm_id}/features/{feature_id}",
    response_model=FeatureResponse,
    summary="Corregir un elemento de la finca",
    responses=errors(401, 403, 404, 409),
)
def update_feature(
    farm_id: str,
    feature_id: uuid.UUID,
    body: FeatureChanges,
    _: MaintainerUser,
    session: SessionDep,
) -> FeatureResponse:
    """404 sin la finca, el elemento o el nodo; 409 si el nodo ya tiene otro sitio; 422 si la
    figura nueva no es válida para su tipo o el elemento no es un sitio de nodo."""
    farms = FarmService(session)
    changes = body.model_dump(exclude_unset=True)
    try:
        if "node" in changes:
            changes["node_id"] = _node_id(session, farm_id, changes.pop("node"))
        feature = farms.update_feature(farm_id, feature_id, FeatureUpdate(**changes))
    except (FarmNotFoundError, NodeNotFoundError) as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except DuplicateFarmError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except InvalidFeatureError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return FeatureResponse.from_core(feature, Names.of(session, farm_id))


@router.delete(
    "/{farm_id}/features/{feature_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Borrar un elemento de la finca",
    responses=errors(401, 403, 404),
)
def delete_feature(
    farm_id: str, feature_id: uuid.UUID, _: MaintainerUser, session: SessionDep
) -> None:
    """404 sin la finca o el elemento."""
    try:
        FarmService(session).delete_feature(farm_id, feature_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


class Names(BaseModel):
    """Los nombres públicos de los lotes y los nodos de una finca, por su id."""

    plots: dict[uuid.UUID, str]
    nodes: dict[uuid.UUID, str]

    @classmethod
    def of(cls, session: SessionDep, mqtt_farm_id: str) -> "Names":
        plots = FarmService(session).list_plots(mqtt_farm_id)
        nodes = DeviceService(session).list_nodes(mqtt_farm_id)
        return cls(
            plots={plot.id: plot.name for plot in plots},
            nodes={node.id: node.mqtt_node_id for node in nodes},
        )


def _node_id(session: SessionDep, mqtt_farm_id: str, mqtt_node_id: str | None) -> uuid.UUID | None:
    """El id del nodo de la finca. Lanza `NodeNotFoundError` si la finca no tiene ese nodo."""
    if mqtt_node_id is None:
        return None
    return DeviceService(session).resolve_node(mqtt_farm_id, mqtt_node_id).id
