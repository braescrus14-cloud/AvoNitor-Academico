"""Lecturas de un nodo: las últimas crudas, el histórico agregado y las anotadas a mano
(pH) (`datos-api.md`, «Telemetría»)."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from avonitor_api.deps import AdminUser, CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.devices.service import (
    AmbiguousNodeError,
    DeviceService,
    NodeNotFoundError,
)
from avonitor_core.domains.farms.service import FarmNotFoundError
from avonitor_core.domains.telemetry.calibration_service import SoilCalibrationService
from avonitor_core.domains.telemetry.history import InvalidRangeError
from avonitor_core.domains.telemetry.schemas import (
    ManualReadingCreate,
    ManualReadingRead,
    ManualReadingValues,
    ManualVariable,
    RecentReadings,
    SoilCalibrationRead,
    SoilCalibrationValues,
    TelemetryVariable,
    VariableHistory,
)
from avonitor_core.domains.telemetry.service import InvalidManualReadingError, TelemetryService

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

# `datos-api.md`: hasta 720 lecturas (una hora a 5 s); 60 por defecto.
RECENT_LIMIT_MAX = 720
RECENT_LIMIT_DEFAULT = 60
# La pantalla de pH muestra los 10 últimos registros; 100 basta para revisar una temporada.
MANUAL_LIMIT_DEFAULT = 10
MANUAL_LIMIT_MAX = 100

PublicId = Annotated[str | None, Query(max_length=40)]


class RecentReadingsResponse(RecentReadings):
    node_id: str


class HistoryResponse(VariableHistory):
    node_id: str


class ManualReadingRequest(ManualReadingValues):
    """Lectura que anota la persona en la web, con el identificador público del nodo. La
    finca sale del nodo y el autor, de la sesión."""

    model_config = ConfigDict(extra="forbid")

    node_id: str = Field(max_length=40)


class ManualReadingResponse(BaseModel):
    """Una lectura manual con el nodo público y el nombre de quien la anotó (`created_by`)."""

    id: int
    node_id: str | None
    variable: ManualVariable
    value: float
    measured_at: datetime
    notes: str | None
    created_by: str | None


def visible_node(
    session: Session, user: UserRead, node_id: str | None, farm_id: str | None
) -> NodeRead:
    """El nodo pedido, si está en una finca que el usuario ve.

    400 sin `node_id` o si el identificador se repite en varias fincas y falta `farm_id`.
    404 igual si no existe o si es de una finca ajena.
    """
    if node_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Falta node_id")
    try:
        farms = AuthService(session).visible_farms(user, farm_id)
        return DeviceService(session).find_node(farms, node_id)
    except (FarmNotFoundError, NodeNotFoundError) as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AmbiguousNodeError as error:
        detail = f"{error}: indique farm_id"
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail) from error


@router.get(
    "/recent",
    response_model=RecentReadingsResponse,
    summary="Últimas lecturas de un nodo",
    responses=errors(400, 401, 403, 404),
)
def recent_readings(
    user: CurrentUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
    limit: Annotated[int, Query(ge=1, le=RECENT_LIMIT_MAX)] = RECENT_LIMIT_DEFAULT,
    after: datetime | None = None,
) -> RecentReadingsResponse:
    """Últimas lecturas crudas, en orden cronológico; con `after`, solo las nuevas."""
    node = visible_node(session, user, node_id, farm_id)
    readings = TelemetryService(session).recent_readings(node.id, limit, after)
    return RecentReadingsResponse(node_id=node.mqtt_node_id, **readings.model_dump())


@router.get(
    "/history",
    response_model=HistoryResponse,
    summary="Histórico de una variable por hora o día",
    responses=errors(400, 401, 403, 404),
)
def history(
    user: CurrentUser,
    session: SessionDep,
    variable: TelemetryVariable,
    start: Annotated[datetime, Query(alias="from")],
    end: Annotated[datetime, Query(alias="to")],
    node_id: PublicId = None,
    farm_id: PublicId = None,
) -> HistoryResponse:
    """Promedio, mínimo y máximo por hora (hasta 7 días) o por día (hasta 90)."""
    node = visible_node(session, user, node_id, farm_id)
    try:
        result = TelemetryService(session).history(node.id, variable, start, end)
    except InvalidRangeError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return HistoryResponse(node_id=node.mqtt_node_id, **result.model_dump())


def manual_responses(
    session: Session, items: Sequence[ManualReadingRead]
) -> list[ManualReadingResponse]:
    devices = DeviceService(session)
    node_ids: dict[uuid.UUID, str] = {}
    for node_id in {item.node_id for item in items if item.node_id is not None}:
        node_ids[node_id] = devices.get_node(node_id).mqtt_node_id
    names = AuthService(session).user_names(item.recorded_by for item in items)
    return [
        ManualReadingResponse(
            id=item.id,
            node_id=None if item.node_id is None else node_ids[item.node_id],
            variable=item.variable,
            value=item.value,
            measured_at=item.measured_at,
            notes=item.notes,
            created_by=names.get(item.recorded_by),
        )
        for item in items
    ]


@router.get(
    "/manual-readings",
    response_model=list[ManualReadingResponse],
    summary="Últimas lecturas anotadas a mano (pH)",
    responses=errors(400, 401, 403, 404),
)
def manual_readings(
    user: CurrentUser,
    session: SessionDep,
    variable: ManualVariable = "soil_ph",
    node_id: PublicId = None,
    farm_id: PublicId = None,
    limit: Annotated[int, Query(ge=1, le=MANUAL_LIMIT_MAX)] = MANUAL_LIMIT_DEFAULT,
) -> list[ManualReadingResponse]:
    """Las de las fincas que ve el usuario, de la tomada más recientemente a la más vieja; con
    `node_id`, solo las de ese nodo."""
    if node_id is not None:
        node = visible_node(session, user, node_id, farm_id)
        farm_ids, node_uuid = [node.farm_id], node.id
    else:
        try:
            farms = AuthService(session).visible_farms(user, farm_id)
        except FarmNotFoundError as error:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
        farm_ids, node_uuid = [farm.id for farm in farms], None
    items = TelemetryService(session).manual_readings(farm_ids, variable, limit, node_uuid)
    return manual_responses(session, items)


@router.post(
    "/manual-readings",
    response_model=ManualReadingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Anotar una lectura manual (pH)",
    responses=errors(400, 401, 403, 404),
)
def record_manual_reading(
    body: ManualReadingRequest, user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> ManualReadingResponse:
    """Guarda la lectura a nombre del usuario. 404 si el nodo no es de una finca que ve; 422
    si `value` sale de 0-14, `measured_at` es futura o `notes` pasa de 200 caracteres."""
    node = visible_node(session, user, body.node_id, farm_id)
    data = ManualReadingCreate(
        **body.model_dump(exclude={"node_id"}),
        farm_id=node.farm_id,
        node_id=node.id,
        recorded_by=user.id,
    )
    try:
        reading = TelemetryService(session).record_manual_reading(data, datetime.now(UTC))
    except InvalidManualReadingError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    return manual_responses(session, [reading])[0]


class SoilCalibrationResponse(BaseModel):
    """La calibración de la sonda del suelo que usa un nodo (ADR 0015). `source` es
    `firmware` (la de fábrica), `auto` (la ajustó el sistema) o `manual`."""

    node_id: str
    farm_id: str
    dry_adc: int
    wet_adc: int
    source: str
    updated_at: datetime | None


def calibration_response(
    session: Session, user: UserRead, node: NodeRead, calibration: SoilCalibrationRead
) -> SoilCalibrationResponse:
    """La calibración con los ids públicos del nodo y de su finca."""
    farm = next(f for f in AuthService(session).visible_farms(user) if f.id == node.farm_id)
    return SoilCalibrationResponse(
        node_id=node.mqtt_node_id,
        farm_id=farm.mqtt_farm_id,
        **calibration.model_dump(include={"dry_adc", "wet_adc", "source", "updated_at"}),
    )


@router.get(
    "/soil-calibration",
    response_model=SoilCalibrationResponse,
    summary="Calibración de la sonda del suelo de un nodo",
    responses=errors(400, 401, 403, 404),
)
def soil_calibration(
    user: CurrentUser, session: SessionDep, node_id: PublicId = None, farm_id: PublicId = None
) -> SoilCalibrationResponse:
    """La que usa el nodo para pasar el ADC a porcentaje. 404 si el nodo no es de una finca que
    ve el usuario."""
    node = visible_node(session, user, node_id, farm_id)
    return calibration_response(
        session, user, node, SoilCalibrationService(session).calibration(node.id)
    )


@router.put(
    "/soil-calibration",
    response_model=SoilCalibrationResponse,
    summary="Corregir a mano la calibración de la sonda",
    responses=errors(400, 401, 403, 404),
)
def set_soil_calibration(
    body: SoilCalibrationValues,
    user: AdminUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
) -> SoilCalibrationResponse:
    """Solo `admin`. Guarda la calibración (`manual`, el ajuste automático ya no la toca) y
    recalcula el porcentaje de las lecturas guardadas del nodo. 422 si el seco no supera al
    mojado en 500 de ADC."""
    node = visible_node(session, user, node_id, farm_id)
    saved = SoilCalibrationService(session).set_manual(node.id, body, user.id)
    return calibration_response(session, user, node, saved)


@router.delete(
    "/soil-calibration",
    response_model=SoilCalibrationResponse,
    summary="Volver a la calibración automática",
    responses=errors(400, 401, 403, 404),
)
def reset_soil_calibration(
    user: AdminUser, session: SessionDep, node_id: PublicId = None, farm_id: PublicId = None
) -> SoilCalibrationResponse:
    """Solo `admin`. Vuelve a la de fábrica y deja que el sistema la ajuste con las lecturas;
    responde la que queda en uso."""
    node = visible_node(session, user, node_id, farm_id)
    calibration = SoilCalibrationService(session).reset(node.id, datetime.now(UTC))
    return calibration_response(session, user, node, calibration)
