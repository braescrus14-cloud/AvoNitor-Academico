"""Riegos hechos a mano fuera del sistema (manguera o regadera) (`datos-api.md`, «Riego a
mano»).

Solo de los nodos de las fincas que ve el usuario. Que el riego cuente en la serie horaria y
quién lo puede borrar lo decide el core (`IrrigationService`); aquí se traducen los
identificadores a los públicos.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from avonitor_api.deps import CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import PublicId, visible_node
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.service import FarmNotFoundError
from avonitor_core.domains.irrigation.schemas import (
    HandWateringCreate,
    HandWateringRead,
    HandWateringValues,
)
from avonitor_core.domains.irrigation.service import (
    HandWateringForbiddenError,
    HandWateringNotFoundError,
    InvalidHandWateringError,
    InvalidRangeError,
    IrrigationService,
)

router = APIRouter(prefix="/irrigation/hand-waterings", tags=["irrigation"])

# Como el historial de órdenes: 20 por defecto y hasta 100.
LIMIT_DEFAULT = 20
LIMIT_MAX = 100


class HandWateringRequest(HandWateringValues):
    """Riego a mano que anota la persona en la web, con el identificador público del nodo. La
    finca sale del nodo y el autor, de la sesión."""

    model_config = ConfigDict(extra="forbid")

    node_id: str = Field(max_length=40)


class HandWateringResponse(BaseModel):
    """Un riego a mano con el nodo público y el nombre de quien lo anotó (`created_by`).
    `is_mine` dice si lo anotó el usuario de la sesión."""

    id: int
    node_id: str
    watered_at: datetime
    duration_min: int | None
    water_l: float | None
    notes: str | None
    created_by: str | None
    is_mine: bool


def _responses(
    session: Session, user: UserRead, items: Sequence[HandWateringRead]
) -> list[HandWateringResponse]:
    devices = DeviceService(session)
    node_ids = {
        node_id: devices.get_node(node_id).mqtt_node_id for node_id in {i.node_id for i in items}
    }
    names = AuthService(session).user_names(item.recorded_by for item in items)
    return [
        HandWateringResponse(
            **item.model_dump(exclude={"farm_id", "node_id", "recorded_by"}),
            node_id=node_ids[item.node_id],
            created_by=names.get(item.recorded_by),
            is_mine=item.recorded_by == user.id,
        )
        for item in items
    ]


def _visible_farm_ids(session: Session, user: UserRead, farm_id: str | None) -> list[uuid.UUID]:
    try:
        return [farm.id for farm in AuthService(session).visible_farms(user, farm_id)]
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


@router.get(
    "",
    response_model=list[HandWateringResponse],
    summary="Riegos hechos a mano",
    responses=errors(400, 401, 403, 404),
)
def list_hand_waterings(
    user: CurrentUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
    start: Annotated[datetime | None, Query(alias="from")] = None,
    end: Annotated[datetime | None, Query(alias="to")] = None,
    limit: Annotated[int, Query(ge=1, le=LIMIT_MAX)] = LIMIT_DEFAULT,
) -> list[HandWateringResponse]:
    """Los de las fincas que ve el usuario, del más reciente al más viejo; con `node_id`, solo
    los de ese nodo, y con `from`/`to`, solo los regados en ese rango. 400 si está invertido."""
    if node_id is not None:
        node = visible_node(session, user, node_id, farm_id)
        farm_ids, node_uuid = [node.farm_id], node.id
    else:
        farm_ids, node_uuid = _visible_farm_ids(session, user, farm_id), None
    try:
        items = IrrigationService(session).hand_waterings(farm_ids, limit, node_uuid, start, end)
    except InvalidRangeError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return _responses(session, user, items)


@router.post(
    "",
    response_model=HandWateringResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Anotar un riego hecho a mano",
    responses=errors(400, 401, 403, 404),
)
def record_hand_watering(
    body: HandWateringRequest, user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> HandWateringResponse:
    """Lo guarda a nombre del usuario. 404 si el nodo no es de una finca que ve; 422 si
    `watered_at` es futura, la duración sale de 1-240 min, los litros de 0-1000 o `notes`
    pasa de 200 caracteres."""
    node = visible_node(session, user, body.node_id, farm_id)
    data = HandWateringCreate(
        **body.model_dump(exclude={"node_id"}),
        farm_id=node.farm_id,
        node_id=node.id,
        recorded_by=user.id,
    )
    try:
        watering = IrrigationService(session).record_hand_watering(data, datetime.now(UTC))
    except InvalidHandWateringError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return _responses(session, user, [watering])[0]


@router.delete(
    "/{watering_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Borrar un riego hecho a mano",
    responses=errors(401, 403, 404),
)
def delete_hand_watering(
    watering_id: Annotated[int, Path(ge=1)], user: CurrentUser, session: SessionDep
) -> None:
    """Lo borra quien lo anotó o un `admin`. 404 si no existe o es de una finca que el usuario
    no ve; 403 si lo anotó otra persona."""
    farm_ids = _visible_farm_ids(session, user, None)
    try:
        IrrigationService(session).delete_hand_watering(
            watering_id, set(farm_ids), user.id, may_delete_any=user.role == "admin"
        )
    except HandWateringNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except HandWateringForbiddenError as error:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from error
