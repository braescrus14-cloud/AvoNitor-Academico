"""Alertas de la finca y sus reglas con umbral (`datos-api.md`, «Alertas»). Qué genera una
alerta lo decide el core."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from avonitor_api.config import settings
from avonitor_api.deps import CurrentUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_api.routers.telemetry import PublicId
from avonitor_core.domains.alerts.schemas import (
    AlertRead,
    AlertRuleRead,
    AlertRuleUpdate,
    AlertStatus,
    Metric,
    Operator,
    Severity,
)
from avonitor_core.domains.alerts.service import (
    AlertNotFoundError,
    AlertRuleNotFoundError,
    AlertService,
    AlertTransitionError,
    InvalidThresholdError,
    NotAnAnomalyError,
)
from avonitor_core.domains.auth.schemas import UserRead
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.farms.service import FarmNotFoundError

router = APIRouter(prefix="/alerts", tags=["alerts"])
STATUSES = ("new", "seen", "resolved")
# Ids que la web avisa de una vez: más que las alertas nuevas que cabe esperar en pantalla.
MAX_DISPLAYED_IDS = 200


class AlertResponse(BaseModel):
    """Una alerta con los identificadores públicos de su finca y su nodo."""

    id: uuid.UUID
    farm_id: str
    node_id: str | None
    kind: str
    severity: Severity
    title: str
    description: str | None
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    displayed_at: datetime | None
    # Solo en `kind = anomaly` (detector `quality`, ADR 0013); `null` en las demás.
    check_key: str | None = None
    model_version: str | None = None
    evidence: dict[str, float] | None = None
    feedback: bool | None = None
    feedback_at: datetime | None = None


class AlertsDisplayed(BaseModel):
    """Alertas que la web acaba de mostrar (P-10)."""

    model_config = ConfigDict(extra="forbid")

    alert_ids: list[uuid.UUID] = Field(min_length=1, max_length=MAX_DISPLAYED_IDS)


class AlertFeedback(BaseModel):
    """Respuesta a «¿Fue correcta?» de una alerta del detector."""

    model_config = ConfigDict(extra="forbid")

    correct: bool


class AlertStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["seen", "resolved"]


class AlertRuleResponse(BaseModel):
    """Una regla con umbral, con los identificadores públicos de su finca y su nodo (`null`
    si vale para toda la finca). `editable` dice si quien pregunta puede ajustarla: así la web
    no repite el permiso."""

    id: uuid.UUID
    farm_id: str
    node_id: str | None
    name: str
    metric_key: Metric
    operator: Operator
    threshold_value: float
    severity: Severity
    is_active: bool
    editable: bool


def can_edit_rules(user: UserRead) -> bool:
    """El admin siempre; el agricultor solo si `API_ALERT_RULES_FARMERS_CAN_EDIT` lo deja
    [PROVISIONAL] (P-36). Las fincas ajenas ya quedan fuera porque no las ve. El técnico nunca:
    ve todas las fincas, pero las reglas no son mantenimiento de nodos [PROVISIONAL]."""
    if user.role == "admin":
        return True
    return user.role == "farmer" and settings.api_alert_rules_farmers_can_edit


def _public_node_ids(
    session: Session, farms: list[FarmRead], node_ids: list[uuid.UUID | None]
) -> dict[uuid.UUID, str]:
    """Identificador público de cada nodo de esas fincas y de los de `node_ids`."""
    devices = DeviceService(session)
    public = {node.id: node.mqtt_node_id for node in devices.nodes_of(farms)}
    for node_id in node_ids:
        # Un nodo desactivado no sale en `nodes_of`, pero su alerta o su regla sigue siendo suya.
        if node_id is not None and node_id not in public:
            public[node_id] = devices.get_node(node_id).mqtt_node_id
    return public


def rule_responses(
    session: Session, farms: list[FarmRead], items: list[AlertRuleRead], editable: bool
) -> list[AlertRuleResponse]:
    farm_ids = {farm.id: farm.mqtt_farm_id for farm in farms}
    node_ids = _public_node_ids(session, farms, [item.node_id for item in items])
    return [
        AlertRuleResponse(
            **item.model_dump(exclude={"farm_id", "node_id", "created_at"}),
            farm_id=farm_ids[item.farm_id],
            node_id=None if item.node_id is None else node_ids[item.node_id],
            editable=editable,
        )
        for item in items
    ]


def alert_responses(
    session: Session, farms: list[FarmRead], items: list[AlertRead]
) -> list[AlertResponse]:
    farm_ids = {farm.id: farm.mqtt_farm_id for farm in farms}
    node_ids = _public_node_ids(session, farms, [item.node_id for item in items])
    return [
        AlertResponse(
            **item.model_dump(exclude={"farm_id", "node_id", "command_id"}),
            farm_id=farm_ids[item.farm_id],
            node_id=None if item.node_id is None else node_ids[item.node_id],
        )
        for item in items
    ]


def _visible_farms(session: Session, user: UserRead, farm_id: str | None = None) -> list[FarmRead]:
    try:
        return AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error


@router.get(
    "",
    response_model=list[AlertResponse],
    summary="Listar alertas",
    responses=errors(401, 403, 404),
)
def list_alerts(
    user: CurrentUser,
    session: SessionDep,
    status_filter: Annotated[str | None, Query(alias="status", max_length=40)] = None,
    farm_id: PublicId = None,
) -> list[AlertResponse]:
    """Alertas de las fincas que ve el usuario: nuevas, más graves y más recientes primero.

    `status` acepta una lista separada por comas (`new,seen`); sin él, todas. 404 si pide una
    finca que no ve.
    """
    statuses = None
    if status_filter:
        statuses = {value.strip() for value in status_filter.split(",")}
        unknown = statuses - set(STATUSES)
        if unknown:
            detail = f"Estado desconocido: {', '.join(sorted(unknown))}. Use {', '.join(STATUSES)}"
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)
    farms = _visible_farms(session, user, farm_id)
    return alert_responses(session, farms, AlertService(session).list_alerts(farms, statuses))


@router.post(
    "/displayed",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Avisar que la web mostró unas alertas",
    responses=errors(401, 403),
)
def alerts_displayed(body: AlertsDisplayed, user: CurrentUser, session: SessionDep) -> Response:
    """Guarda la primera vez que una web mostró cada alerta, con la hora del servidor, para
    medir la latencia de V5 (RNF-04, P-10). Ignora sin error las ajenas, las inexistentes y
    las ya mostradas: dos pestañas avisan las mismas y vale la primera."""
    farms = _visible_farms(session, user)
    AlertService(session).mark_displayed(body.alert_ids, farms, datetime.now(UTC))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Marcar una alerta como vista o resuelta",
    responses=errors(401, 403, 404, 409),
)
def change_alert_status(
    alert_id: uuid.UUID, change: AlertStatusChange, user: CurrentUser, session: SessionDep
) -> AlertResponse:
    """Solo avanza `new → seen → resolved` o `new → resolved`: 409 en otro caso. 404 si la
    alerta no existe o es de una finca que el usuario no ve."""
    farms = _visible_farms(session, user)
    try:
        alert = AlertService(session).update_status(
            alert_id, farms, change.status, datetime.now(UTC)
        )
    except AlertNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AlertTransitionError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return alert_responses(session, farms, [alert])[0]


@router.post(
    "/{alert_id}/feedback",
    response_model=AlertResponse,
    summary="Responder «¿Fue correcta?» a una alerta del modelo",
    responses=errors(401, 403, 404, 409),
)
def answer_alert_feedback(
    alert_id: uuid.UUID, body: AlertFeedback, user: CurrentUser, session: SessionDep
) -> AlertResponse:
    """Guarda si la alerta del detector `quality` fue correcta, con quién y cuándo (ADR 0013):
    es la etiqueta real con que se mide el detector. Responde cualquiera que vea la finca y una
    respuesta nueva reemplaza a la anterior. 404 si no existe o es de una finca ajena; 409 si
    no es una alerta del modelo."""
    farms = _visible_farms(session, user)
    try:
        alert = AlertService(session).answer_feedback(
            alert_id, farms, body.correct, user.id, datetime.now(UTC)
        )
    except AlertNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except NotAnAnomalyError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return alert_responses(session, farms, [alert])[0]


@router.get(
    "/rules",
    response_model=list[AlertRuleResponse],
    summary="Listar las reglas de alerta",
    responses=errors(401, 403, 404),
)
def list_alert_rules(
    user: CurrentUser, session: SessionDep, farm_id: PublicId = None
) -> list[AlertRuleResponse]:
    """Reglas con umbral de las fincas que ve el usuario, activas o no (P-36). 404 si pide una
    finca que no ve."""
    farms = _visible_farms(session, user, farm_id)
    rules = AlertService(session).rules_of_farms(farms)
    return rule_responses(session, farms, rules, can_edit_rules(user))


@router.patch(
    "/rules/{rule_id}",
    response_model=AlertRuleResponse,
    summary="Ajustar una regla de alerta",
    responses=errors(400, 401, 403, 404),
)
def update_alert_rule(
    rule_id: uuid.UUID, change: AlertRuleUpdate, user: CurrentUser, session: SessionDep
) -> AlertRuleResponse:
    """Cambia el umbral, la gravedad o si la regla está activa; vale para las alertas que se
    generen desde ahora. Solo el admin, salvo que `API_ALERT_RULES_FARMERS_CAN_EDIT` deje al
    agricultor en sus fincas [PROVISIONAL]: 403. 404 si la regla no existe o es de una finca
    que no ve; 400 si el umbral sale del rango de la variable."""
    if not can_edit_rules(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un administrador ajusta las reglas")
    farms = _visible_farms(session, user)
    try:
        rule = AlertService(session).update_rule(rule_id, farms, change)
    except AlertRuleNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except InvalidThresholdError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return rule_responses(session, farms, [rule], editable=True)[0]
