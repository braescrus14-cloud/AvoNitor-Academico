"""Bombas de riego, su fuente de agua y su histórico de litros (`datos-api.md`, «Agua»).

Solo de las fincas que ve el usuario: una bomba de otra finca responde 404, como una que no
existe. Dar de alta y cambiar una bomba es del administrador; medir el nivel de la fuente lo
puede hacer quien ve la finca, como el pH. Qué se acepta y cuánta agua queda lo decide el core
(`WaterService`); aquí se traducen los identificadores a los públicos.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from avonitor_api.deps import AdminUser, CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AmbiguousFarmError, AuthService
from avonitor_core.domains.devices.service import (
    AmbiguousNodeError,
    DeviceService,
    NodeNotFoundError,
)
from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.farms.service import FarmNotFoundError
from avonitor_core.domains.water.schemas import (
    MAX_CAPACITY_L,
    MAX_HISTORY_DAYS,
    MAX_PUMP_FLOW_LPM,
    PumpCreate,
    PumpRead,
    PumpUpdate,
    PumpWaterHistory,
    SourceKind,
    WaterLevel,
    WaterLevelCreate,
)
from avonitor_core.domains.water.service import (
    DuplicatePumpError,
    InvalidPumpError,
    PumpNotFoundError,
    WaterService,
)

router = APIRouter(prefix="/water", tags=["water"])

# Una semana es lo que la pantalla de Riego muestra al abrir.
HISTORY_DAYS_DEFAULT = 7

PumpPath = Annotated[uuid.UUID, Path()]
NodeIds = Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=50)]


class PumpRequest(BaseModel):
    """Una bomba nueva. `node_ids` son los identificadores públicos de los nodos que riega."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    source_kind: SourceKind
    source_capacity_l: float | None = Field(default=None, gt=0, le=MAX_CAPACITY_L)
    max_flow_lpm: float | None = Field(default=None, gt=0, le=MAX_PUMP_FLOW_LPM)
    node_ids: NodeIds = []


class PumpChangeRequest(BaseModel):
    """Cambios de una bomba, solo los enviados. `node_ids` reemplaza sus nodos."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=80)
    source_capacity_l: float | None = Field(default=None, gt=0, le=MAX_CAPACITY_L)
    max_flow_lpm: float | None = Field(default=None, gt=0, le=MAX_PUMP_FLOW_LPM)
    node_ids: NodeIds | None = None


class PumpResponse(BaseModel):
    """Una bomba con los identificadores públicos de su finca y sus nodos."""

    id: uuid.UUID
    farm_id: str
    name: str
    source_kind: SourceKind
    source_capacity_l: float | None
    max_flow_lpm: float | None
    node_ids: list[str]
    level: WaterLevel | None
    water_today_l: float
    water_total_l: float


def _farms(session: Session, user: UserRead, farm_id: str | None) -> list[FarmRead]:
    try:
        return AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


def _response(session: Session, pump: PumpRead, farms: Sequence[FarmRead]) -> PumpResponse:
    devices = DeviceService(session)
    farm = next(farm for farm in farms if farm.id == pump.farm_id)
    return PumpResponse(
        **pump.model_dump(exclude={"farm_id", "node_ids"}),
        farm_id=farm.mqtt_farm_id,
        node_ids=[devices.get_node(node_id).mqtt_node_id for node_id in pump.node_ids],
    )


def _visible_pump(
    session: Session, user: UserRead, pump_id: uuid.UUID
) -> tuple[PumpRead, list[FarmRead]]:
    """La bomba si es de una finca que ve el usuario; 404 igual si no existe o no la ve."""
    farms = _farms(session, user, None)
    try:
        pump = WaterService(session).get_pump(pump_id, datetime.now(UTC))
    except PumpNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    if pump.farm_id not in {farm.id for farm in farms}:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe la bomba {pump_id}")
    return pump, farms


def _node_uuids(session: Session, farm: FarmRead, node_ids: Sequence[str]) -> list[uuid.UUID]:
    try:
        return [DeviceService(session).find_node([farm], node_id).id for node_id in node_ids]
    except (NodeNotFoundError, AmbiguousNodeError) as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error


def _invalid(error: Exception) -> HTTPException:
    """409 por un nombre repetido; 422 por lo demás, con el motivo de Pydantic sin su prefijo
    técnico (la web lo muestra tal cual)."""
    if isinstance(error, DuplicatePumpError):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    if isinstance(error, ValidationError):
        detail = "; ".join(e["msg"].removeprefix("Value error, ") for e in error.errors())
        return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))


@router.get(
    "/pumps",
    response_model=list[PumpResponse],
    summary="Bombas de la finca con el agua de su fuente",
    responses=errors(401, 403, 404),
)
def list_pumps(
    user: CurrentUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> list[PumpResponse]:
    """Las bombas de las fincas que ve el usuario, por nombre. Con `farm_id`, solo esa."""
    farms = _farms(session, user, farm_id)
    pumps = WaterService(session).pumps_of([farm.id for farm in farms], datetime.now(UTC))
    return [_response(session, pump, farms) for pump in pumps]


@router.post(
    "/pumps",
    response_model=PumpResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Dar de alta una bomba",
    responses=errors(400, 401, 403, 404, 409),
)
def create_pump(
    body: PumpRequest,
    user: AdminUser,
    session: SessionDep,
    farm_id: Annotated[str | None, Query(max_length=40)] = None,
) -> PumpResponse:
    """Solo el administrador. 409 si ya hay una bomba con ese nombre en la finca; 422 si un
    nodo no es de la finca o si la red lleva capacidad."""
    try:
        farm = AuthService(session).visible_farm(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AmbiguousFarmError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    try:
        data = PumpCreate(
            **body.model_dump(exclude={"node_ids"}),
            node_ids=_node_uuids(session, farm, body.node_ids),
        )
        pump = WaterService(session).create_pump(farm.id, data, datetime.now(UTC))
    except (DuplicatePumpError, InvalidPumpError, ValidationError) as error:
        raise _invalid(error) from error
    return _response(session, pump, [farm])


@router.patch(
    "/pumps/{pump_id}",
    response_model=PumpResponse,
    summary="Cambiar una bomba o los nodos que riega",
    responses=errors(401, 403, 404, 409),
)
def update_pump(
    pump_id: PumpPath, body: PumpChangeRequest, user: AdminUser, session: SessionDep
) -> PumpResponse:
    """Solo el administrador; cambia solo lo enviado."""
    pump, farms = _visible_pump(session, user, pump_id)
    farm = next(farm for farm in farms if farm.id == pump.farm_id)
    fields = body.model_dump(exclude_unset=True, exclude={"node_ids"})
    if body.node_ids is not None:
        fields["node_ids"] = _node_uuids(session, farm, body.node_ids)
    try:
        changed = WaterService(session).update_pump(
            pump_id, PumpUpdate(**fields), datetime.now(UTC)
        )
    except (DuplicatePumpError, InvalidPumpError, ValidationError) as error:
        raise _invalid(error) from error
    return _response(session, changed, farms)


@router.post(
    "/pumps/{pump_id}/levels",
    response_model=PumpResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar el nivel de agua de la fuente",
    responses=errors(401, 403, 404),
)
def record_level(
    pump_id: PumpPath, body: WaterLevelCreate, user: CurrentUser, session: SessionDep
) -> PumpResponse:
    """Una medición a mano. 422 en la red, si pasa la capacidad o si es de una hora futura."""
    _, farms = _visible_pump(session, user, pump_id)
    try:
        pump = WaterService(session).record_level(pump_id, body, user.id, datetime.now(UTC))
    except InvalidPumpError as error:
        raise _invalid(error) from error
    return _response(session, pump, farms)


@router.get(
    "/pumps/{pump_id}/history",
    response_model=PumpWaterHistory,
    summary="Litros regados por día",
    responses=errors(401, 403, 404),
)
def water_history(
    pump_id: PumpPath,
    user: CurrentUser,
    session: SessionDep,
    days: Annotated[int, Query(ge=1, le=MAX_HISTORY_DAYS)] = HISTORY_DAYS_DEFAULT,
) -> PumpWaterHistory:
    """Un valor por día de la finca, del más viejo a hoy, y su suma."""
    _visible_pump(session, user, pump_id)
    return WaterService(session).water_history(pump_id, days, datetime.now(UTC))
