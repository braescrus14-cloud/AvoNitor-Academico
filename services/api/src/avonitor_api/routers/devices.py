"""Nodos con su estado y su última lectura, solo de las fincas que ve el usuario, y para
Sistema › Sensores (`admin` y `technician`) su salud y el kit de sensores de cada uno. El alta
y la edición de nodos también son de `admin` y `technician` [PROVISIONAL]."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from avonitor_api.deps import CurrentUser, MaintainerUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import visible_node
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.kit import InvalidKitError
from avonitor_core.domains.devices.schemas import (
    KitComponentRead,
    KitItem,
    KitSensorRead,
    KitUpdate,
    NodeHealth,
    NodeKitRead,
    NodeOverview,
)
from avonitor_core.domains.devices.service import DeviceService, InvalidNodeError
from avonitor_core.domains.farms.schemas import PUBLIC_ID_PATTERN, FarmRead
from avonitor_core.domains.farms.service import FarmNotFoundError
from avonitor_core.farm_setup import edit_node, new_node

router = APIRouter(prefix="/devices", tags=["devices"])
# Sistema › Sensores: para un `admin` o un `technician`.
system_router = APIRouter(prefix="/system", tags=["devices"])


@router.get(
    "",
    response_model=list[NodeOverview],
    summary="Nodos con su estado y última lectura",
    responses=errors(401, 403, 404),
)
def list_devices(
    user: CurrentUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> list[NodeOverview]:
    """Un elemento por nodo activo. Con `farm_id`, solo los de esa finca.

    Una finca que no existe y una que el usuario no ve responden igual (404): así no se
    revela que existe.
    """
    try:
        farms = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return DeviceService(session).node_overviews(farms, datetime.now(UTC))


class NewNode(BaseModel):
    """Alta de un nodo en un lote. `node_id` es el del tópico MQTT y tiene que coincidir con el
    que se configura en el portal del nodo."""

    model_config = ConfigDict(extra="forbid")

    farm_id: str = Field(max_length=40, pattern=PUBLIC_ID_PATTERN)
    plot: str = Field(min_length=1, max_length=100)
    node_id: str = Field(max_length=40, pattern=PUBLIC_ID_PATTERN)
    name: str = Field(min_length=1, max_length=100)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, decimal_places=6)


class NodeCreated(BaseModel):
    node_id: str
    farm_id: str
    name: str
    lot: str


@router.post(
    "",
    response_model=NodeCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nodo en un lote",
    responses=errors(401, 403, 404, 409),
)
def create_device(body: NewNode, _: MaintainerUser, session: SessionDep) -> NodeCreated:
    """Registra el nodo. 404 si la finca o el lote no existen; 409 si la finca ya tiene ese
    nodo; 422 si llega solo una de las dos coordenadas."""
    try:
        node = new_node(
            session,
            body.farm_id,
            body.plot,
            body.node_id,
            body.name,
            body.latitude,
            body.longitude,
        )
    except ValidationError as error:
        # La regla de las coordenadas vive en `NodeCreate` del core; se responde como un 422
        # de la petición, con el mensaje en español de `errors.py`.
        raise RequestValidationError(error.errors(include_url=False)) from error
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except InvalidNodeError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return NodeCreated(
        node_id=node.mqtt_node_id, farm_id=body.farm_id, name=node.name, lot=body.plot
    )


class NodeEdit(BaseModel):
    """Cambios a un nodo; lo que no venga queda igual. `node_id` no se cambia: es el del tópico
    MQTT, configurado en el portal del nodo."""

    model_config = ConfigDict(extra="forbid")

    plot: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90, decimal_places=6)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180, decimal_places=6)


@router.patch(
    "/{node_id}",
    response_model=NodeCreated,
    summary="Editar un nodo",
    responses=errors(400, 401, 403, 404),
)
def update_device(
    node_id: str,
    body: NodeEdit,
    user: MaintainerUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> NodeCreated:
    """Cambia el nombre, el lote o la ubicación. 404 si el nodo no existe; 400 si la finca no
    tiene ese lote o si el nodo se repite en varias fincas y falta `farm_id`; 422 si llega una
    sola coordenada o el `node_id`."""
    node = visible_node(session, user, node_id, farm_id)
    try:
        updated, lot = edit_node(session, node, body.plot, body.name, body.latitude, body.longitude)
    except ValidationError as error:
        raise RequestValidationError(error.errors(include_url=False)) from error
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    farm = next(f for f in AuthService(session).visible_farms(user) if f.id == node.farm_id)
    return NodeCreated(
        node_id=updated.mqtt_node_id, farm_id=farm.mqtt_farm_id, name=updated.name, lot=lot
    )


@system_router.get(
    "/sensors",
    response_model=list[NodeHealth],
    summary="Salud de cada nodo, sensor y actuador",
    responses=errors(401, 403),
)
def sensor_health(user: MaintainerUser, session: SessionDep) -> list[NodeHealth]:
    """Nodos activos de todas las fincas con sus lecturas y su pérdida de la última hora, la
    señal y el estado de cada sensor y actuador. 403 a un `farmer`."""
    farms = AuthService(session).visible_farms(user)
    return DeviceService(session).node_health(farms, datetime.now(UTC))


@system_router.get(
    "/kit-catalog",
    response_model=list[KitComponentRead],
    summary="Componentes que puede llevar un nodo",
    responses=errors(401, 403),
)
def kit_catalog(_: MaintainerUser, session: SessionDep) -> list[KitComponentRead]:
    """Catálogo de sensores con sus especificaciones (señal, pin, rango, precisión)."""
    return DeviceService(session).kit_catalog()


class NodeKit(BaseModel):
    """Kit de un nodo con sus identificadores públicos. `defined` es falso mientras el nodo
    usa el kit de fábrica del firmware."""

    node_id: str
    farm_id: str
    name: str
    defined: bool
    items: list[KitItem]
    sensors: list[KitSensorRead]


def _public_kit(kit: NodeKitRead, node_id: str, farm: FarmRead, name: str) -> NodeKit:
    return NodeKit(
        node_id=node_id,
        farm_id=farm.mqtt_farm_id,
        name=name,
        defined=kit.defined,
        items=kit.items,
        sensors=kit.sensors,
    )


@system_router.get(
    "/kits",
    response_model=list[NodeKit],
    summary="Kit de sensores de cada nodo",
    responses=errors(401, 403, 404),
)
def list_kits(
    user: MaintainerUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> list[NodeKit]:
    """Un elemento por nodo activo; con `farm_id`, solo los de esa finca."""
    try:
        farms = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    devices = DeviceService(session)
    by_id = {farm.id: farm for farm in farms}
    return [
        _public_kit(devices.node_kit(node.id), node.mqtt_node_id, by_id[node.farm_id], node.name)
        for node in devices.nodes_of(farms)
    ]


@system_router.put(
    "/kits/{node_id}",
    response_model=NodeKit,
    summary="Definir el kit de sensores de un nodo",
    responses=errors(400, 401, 403, 404),
)
def set_kit(
    node_id: str,
    body: KitUpdate,
    user: MaintainerUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> NodeKit:
    """Reemplaza el kit del nodo con modelos del catálogo. 422 si un modelo no está en el
    catálogo o pide más unidades de las que caben; 400 si el nodo se repite en varias fincas
    y falta `farm_id`. Cambiar el kit no reconfigura el nodo: documenta su hardware."""
    node = visible_node(session, user, node_id, farm_id)
    try:
        kit = DeviceService(session).set_kit(node.id, body)
    except InvalidKitError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    farm = next(f for f in AuthService(session).visible_farms(user) if f.id == node.farm_id)
    return _public_kit(kit, node.mqtt_node_id, farm, node.name)
