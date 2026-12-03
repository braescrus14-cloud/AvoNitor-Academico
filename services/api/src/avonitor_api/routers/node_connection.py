"""Conectar un nodo (ADR 0014): su código de conexión y la prueba en vivo. Solo un `admin` o un
`technician` [PROVISIONAL].

El código lleva la contraseña del nodo en el broker, así que la respuesta no se guarda en ninguna
caché. Las reglas están en el core (`NodeConnectionService`). Va aparte de `devices.py` para que
ese archivo no pase de ~300 líneas; es el mismo dominio y la misma etiqueta.
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import AwareDatetime

from avonitor_api.deps import MaintainerUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core import config as core_config
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.devices.connection import (
    ConnectionNotConfiguredError,
    NodeConnectionService,
)
from avonitor_core.domains.devices.schemas import ConnectionCheck, ConnectionCodeRead
from avonitor_core.domains.devices.service import NodeNotFoundError
from avonitor_core.domains.farms.schemas import PUBLIC_ID_PATTERN
from avonitor_core.domains.farms.service import FarmNotFoundError

router = APIRouter(prefix="/devices", tags=["devices"])

FarmQuery = Annotated[str, Query(max_length=40, pattern=PUBLIC_ID_PATTERN)]


def _service(user: MaintainerUser, session: SessionDep, farm_id: str) -> NodeConnectionService:
    """El servicio, después de comprobar que el usuario ve la finca (404 si no)."""
    try:
        AuthService(session).visible_farms(user, farm_id)
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    # Se lee aquí y no al importar: así las pruebas cambian la configuración del broker.
    return NodeConnectionService(session, core_config.settings)


@router.post(
    "/{node_id}/connection-code",
    response_model=ConnectionCodeRead,
    summary="Preparar el código de conexión de un nodo",
    responses=errors(401, 403, 404, 503),
)
def prepare_connection_code(
    node_id: str, farm_id: FarmQuery, user: MaintainerUser, session: SessionDep, response: Response
) -> ConnectionCodeRead:
    """Un código nuevo con una contraseña nueva para el nodo; la anterior deja de servir cuando
    se cambia en el broker. 404 sin la finca o el nodo; 503 si el servidor no tiene los datos
    del broker de los nodos (`NODE_MQTT_*`)."""
    service = _service(user, session, farm_id)
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.prepare(farm_id, node_id, datetime.now(UTC))
    except NodeNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except ConnectionNotConfiguredError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error


@router.get(
    "/{node_id}/connection-check",
    response_model=ConnectionCheck,
    summary="Probar en vivo la conexión de un nodo",
    responses=errors(401, 403, 404),
)
def check_connection(
    node_id: str,
    farm_id: FarmQuery,
    user: MaintainerUser,
    session: SessionDep,
    since: AwareDatetime | None = None,
) -> ConnectionCheck:
    """Paso a paso: conexión con el servidor, primera lectura, sensores y señal. Con `since`
    (cuando se preparó el código) solo cuenta lo que llegó después. 404 sin la finca o el nodo."""
    service = _service(user, session, farm_id)
    try:
        return service.check(farm_id, node_id, since, datetime.now(UTC))
    except NodeNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
