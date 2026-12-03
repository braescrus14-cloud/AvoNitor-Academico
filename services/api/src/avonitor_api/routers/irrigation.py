"""Recomendaciones, órdenes de riego y análisis del modelo (`datos-api.md`, «Riego» y
«Análisis»).

Solo de los nodos de las fincas que ve el usuario. Qué se recomienda, qué orden se acepta y
por qué lo decide el core (`IrrigationService`); aquí se traducen los identificadores a los
públicos. Las órdenes no se publican aquí: el ingestor las envía al nodo (ADR 0008).
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy.orm import Session

from avonitor_api.deps import CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import PublicId, visible_node
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.schemas import NodeRead
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService
from avonitor_core.domains.irrigation.recommendation import SUMMARY_FEATURES
from avonitor_core.domains.irrigation.schemas import (
    FARMER_SETTINGS,
    Action,
    ActiveCommand,
    CommandCreate,
    CommandRead,
    CommandStatus,
    ModelCardRead,
    NodeSettingsUpdate,
    Origin,
    RecommendationRead,
    Trigger,
)
from avonitor_core.domains.irrigation.service import (
    CommandConflictError,
    InvalidCommandError,
    IrrigationService,
)

router = APIRouter(prefix="/irrigation", tags=["irrigation"])
analysis_router = APIRouter(prefix="/analysis", tags=["irrigation"])

# `datos-api.md`: el historial de análisis y el de órdenes piden 20 por defecto.
RUNS_LIMIT_DEFAULT = 20
RUNS_LIMIT_MAX = 100
COMMANDS_LIMIT_DEFAULT = 20
COMMANDS_LIMIT_MAX = 100

NodePath = Annotated[str, Path(max_length=40)]


class RecommendationResponse(BaseModel):
    """Una ejecución del análisis, con los identificadores públicos del nodo y la finca.

    `inputs` son las seis variables del FDC que muestra la web; el vector completo que vio el
    modelo queda guardado en el core. `model_version` y `probability` son `None` si no se
    pudo consultar el modelo, y entonces `reason` dice por qué.
    """

    id: uuid.UUID
    node_id: str
    farm_id: str
    created_at: datetime
    irrigation_recommended: bool
    probability: float | None
    reason: str | None
    model_version: str | None
    trigger: Trigger
    inputs: dict[str, float | None]


class CommandRequest(BaseModel):
    """Lo que pide la web: `start` con `duration_s` o `stop`. El origen y el autor los pone la
    API; los límites (60-3600 s y el máximo del nodo) los revisa el core."""

    model_config = ConfigDict(extra="forbid")

    action: Action
    duration_s: int | None = None


class CommandResponse(BaseModel):
    """Una orden de riego con el identificador público del nodo y el nombre de quien la pidió
    (`None` en un riego automático). `status` es `pending` hasta que llega el ack del nodo."""

    command_id: uuid.UUID
    node_id: str
    action: Action
    duration_s: int | None
    origin: Origin
    issued_at: datetime
    status: CommandStatus
    detail: str | None
    requested_by: str | None
    finished_at: datetime | None
    end_reason: str | None
    water_volume_l: float | None
    water_volume_source: str | None


class IrrigationStatusResponse(BaseModel):
    """Estado de riego del nodo con su identificador público. `active_command` es `None` con
    la válvula cerrada y sin órdenes por cumplir; `water_volume_l` es `None` sin caudal
    nominal configurado. `rain_blocks_irrigation` dice si la probabilidad de lluvia
    (`rain_probability_pct`, próximas 24 h) veta el riego automático (DEC-004)."""

    node_id: str
    online: bool
    valve_open: bool
    automatic_mode: bool
    max_duration_s: int
    active_command: ActiveCommand | None
    water_today_l: float
    rain_probability_pct: float | None
    rain_blocks_irrigation: bool


class SettingsResponse(BaseModel):
    """Ajustes de riego del nodo después del cambio (todos, no solo los enviados)."""

    automatic_mode: bool
    max_duration_s: int
    soil_moisture_trigger_pct: float
    read_interval_s: int
    nominal_flow_lpm: float | None


def visible_nodes(
    session: Session, user: UserRead, node_id: str | None, farm_id: str | None
) -> list[NodeRead]:
    """El nodo pedido, o los nodos activos de las fincas que ve el usuario. 404 si no los ve."""
    if node_id is not None:
        return [visible_node(session, user, node_id, farm_id)]
    try:
        farms = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return DeviceService(session).nodes_of(farms)


def responses(
    session: Session, nodes: Sequence[NodeRead], items: Sequence[RecommendationRead]
) -> list[RecommendationResponse]:
    by_id = {node.id: node for node in nodes}
    farm_ids = {farm.id: farm.mqtt_farm_id for farm in FarmService(session).list_farms()}
    return [
        RecommendationResponse(
            id=item.id,
            node_id=by_id[item.node_id].mqtt_node_id,
            farm_id=farm_ids[by_id[item.node_id].farm_id],
            created_at=item.created_at,
            irrigation_recommended=item.irrigation_recommended,
            probability=item.probability,
            reason=item.reason,
            model_version=item.model_version,
            trigger=item.trigger,
            inputs={name: item.inputs.get(name) for name in SUMMARY_FEATURES},
        )
        for item in items
    ]


def command_responses(
    session: Session, nodes: Sequence[NodeRead], items: Sequence[CommandRead]
) -> list[CommandResponse]:
    public_ids = {node.id: node.mqtt_node_id for node in nodes}
    names = AuthService(session).user_names(i.requested_by for i in items if i.requested_by)
    return [
        CommandResponse(
            **item.model_dump(exclude={"node_id", "requested_by", "recommendation_id"}),
            node_id=public_ids[item.node_id],
            requested_by=None if item.requested_by is None else names.get(item.requested_by),
        )
        for item in items
    ]


def _validation_detail(error: ValidationError) -> str:
    # El mensaje de Pydantic sin el prefijo técnico: la web lo muestra tal cual.
    return "; ".join(e["msg"].removeprefix("Value error, ") for e in error.errors())


@router.get(
    "/recommendations/latest",
    response_model=list[RecommendationResponse],
    summary="Última recomendación de riego por nodo",
    responses=errors(400, 401, 403, 404),
)
def latest_recommendations(
    user: CurrentUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
) -> list[RecommendationResponse]:
    """La última recomendación de cada nodo; con `node_id`, solo la de ese nodo."""
    nodes = visible_nodes(session, user, node_id, farm_id)
    latest = IrrigationService(session).latest_recommendations([n.id for n in nodes])
    return responses(session, nodes, latest)


@analysis_router.get(
    "/model",
    response_model=ModelCardRead,
    summary="Ficha del modelo de riego vigente",
    responses=errors(401, 403, 404),
)
def analysis_model(user: CurrentUser, session: SessionDep) -> ModelCardRead:
    """Versión, algoritmo, variables, métricas de `ml/` frente a las metas (RNF-01, RNF-02) y
    la próxima ejecución programada. 404 si no hay un modelo vigente
    (`avonitor-register-model`). El modelo es el mismo para todas las fincas."""
    card = IrrigationService(session).model_card(datetime.now(UTC))
    if card is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No hay un modelo de riego vigente")
    return card


@analysis_router.get(
    "/runs",
    response_model=list[RecommendationResponse],
    summary="Historial de análisis del modelo",
    responses=errors(400, 401, 403, 404),
)
def analysis_runs(
    user: CurrentUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
    limit: Annotated[int, Query(ge=1, le=RUNS_LIMIT_MAX)] = RUNS_LIMIT_DEFAULT,
) -> list[RecommendationResponse]:
    """Las ejecuciones más recientes, de la más nueva a la más vieja."""
    nodes = visible_nodes(session, user, node_id, farm_id)
    runs = IrrigationService(session).recommendations([n.id for n in nodes], limit)
    return responses(session, nodes, runs)


@analysis_router.post(
    "/runs",
    response_model=list[RecommendationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Analizar ahora los nodos en línea",
    responses=errors(401, 403, 404, 409),
)
def run_analysis(
    user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> list[RecommendationResponse]:
    """Analiza ya los nodos en línea (`trigger=manual`) y devuelve las ejecuciones nuevas.

    409 si no hay nodos en línea. Un nodo cuyo análisis falla queda en el log y no aparece.
    """
    try:
        farms = AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    nodes = DeviceService(session).nodes_of(farms, online_only=True)
    if not nodes:
        raise HTTPException(status.HTTP_409_CONFLICT, "No hay nodos en línea para analizar")
    batch = IrrigationService(session).recommend_nodes(nodes, datetime.now(UTC), "manual")
    return responses(session, nodes, batch.recommendations)


@router.get(
    "/nodes/{node_id}",
    response_model=IrrigationStatusResponse,
    summary="Estado de riego de un nodo",
    responses=errors(400, 401, 403, 404),
)
def irrigation_status(
    node_id: NodePath, user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> IrrigationStatusResponse:
    """Válvula, riego en curso (con su fin y sus litros), modo automático y agua de hoy."""
    node = visible_node(session, user, node_id, farm_id)
    current = IrrigationService(session).irrigation_status(node.id, datetime.now(UTC))
    return IrrigationStatusResponse(
        **current.model_dump(exclude={"node_id"}), node_id=node.mqtt_node_id
    )


@router.post(
    "/nodes/{node_id}/commands",
    response_model=CommandResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Encender o apagar el riego de un nodo",
    responses=errors(400, 401, 403, 404, 409),
)
def send_command(
    node_id: NodePath,
    body: CommandRequest,
    user: CurrentUser,
    session: SessionDep,
    farm_id: PublicId = None,
) -> CommandResponse:
    """Registra la orden `pending`; el ingestor la envía y su estado cambia con el ack.

    409 si el nodo está desconectado o si se pide `start` mientras ya riega. 422 si falta
    `duration_s`, si está fuera de 60-3600 s o si pasa el máximo del nodo.
    """
    node = visible_node(session, user, node_id, farm_id)
    try:
        data = CommandCreate(
            node_id=node.id,
            action=body.action,
            duration_s=body.duration_s,
            origin="manual",
            requested_by=user.id,
        )
        command = IrrigationService(session).request_command(data, datetime.now(UTC))
    except ValidationError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, _validation_detail(error)
        ) from error
    except InvalidCommandError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    except CommandConflictError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return command_responses(session, [node], [command])[0]


@router.get(
    "/commands",
    response_model=list[CommandResponse],
    summary="Historial de órdenes de riego",
    responses=errors(400, 401, 403, 404),
)
def command_history(
    user: CurrentUser,
    session: SessionDep,
    node_id: PublicId = None,
    farm_id: PublicId = None,
    limit: Annotated[int, Query(ge=1, le=COMMANDS_LIMIT_MAX)] = COMMANDS_LIMIT_DEFAULT,
) -> list[CommandResponse]:
    """Las órdenes más recientes, de la más nueva a la más vieja; con `node_id`, las de ese
    nodo."""
    nodes = visible_nodes(session, user, node_id, farm_id)
    items = IrrigationService(session).command_history([n.id for n in nodes], limit)
    return command_responses(session, nodes, items)


@router.patch(
    "/nodes/{node_id}/settings",
    response_model=SettingsResponse,
    summary="Cambiar el modo automático o los parámetros de riego de un nodo",
    responses=errors(400, 401, 403, 404),
)
def update_settings(
    node_id: NodePath,
    body: NodeSettingsUpdate,
    user: CurrentUser,
    session: SessionDep,
    farm_id: PublicId = None,
) -> SettingsResponse:
    """Cambia solo lo enviado. El modo automático lo cambia cualquier usuario con acceso a la
    finca (RF-15); el máximo, el umbral, el intervalo y el caudal, solo un `admin` (RF-20).

    422 con el rango si un valor se sale de él.
    """
    node = visible_node(session, user, node_id, farm_id)
    restricted = body.model_fields_set - FARMER_SETTINGS
    if restricted and user.role != "admin":
        names = ", ".join(sorted(restricted))
        raise HTTPException(status.HTTP_403_FORBIDDEN, f"Solo un admin cambia {names}")
    settings = IrrigationService(session).update_node_settings(node.id, body, user.id)
    return SettingsResponse(**settings.model_dump())
