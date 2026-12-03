"""Dependencias compartidas por los routers: sesión de BD, usuario actual y rol."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from avonitor_api.config import settings
from avonitor_api.openapi import BEARER_DESCRIPTION
from avonitor_api.security import InvalidTokenError, decode_access_token
from avonitor_core.db import session_scope
from avonitor_core.domains.auth.schemas import RoleName, UserRead
from avonitor_core.domains.auth.service import AuthService, UserNotFoundError

SessionDep = Annotated[Session, Depends(session_scope)]

# auto_error=False: sin cabecera se responde 401 con el mismo mensaje que un token inválido.
_bearer = HTTPBearer(auto_error=False, description=BEARER_DESCRIPTION)
PASSWORD_CHANGE_REQUIRED = "Cambie la contraseña temporal antes de continuar"
_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Sesión inválida o vencida",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_signed_in_user(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UserRead:
    """Dueño del token `Authorization: Bearer`, activo o invitado. 401 si falta, no sirve o
    el usuario ya no puede entrar."""
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        user_id = decode_access_token(
            credentials.credentials, settings.signing_key, datetime.now(UTC)
        )
        return AuthService(session).get_signed_in_user(user_id)
    except (InvalidTokenError, UserNotFoundError) as error:
        raise _UNAUTHORIZED from error


# Solo para `/auth/me` y el cambio de contraseña: lo único que puede hacer un invitado.
SignedInUser = Annotated[UserRead, Depends(get_signed_in_user)]


def get_current_user(user: SignedInUser) -> UserRead:
    """Usuario activo. Al invitado le responde 403 hasta que cambie la contraseña temporal."""
    if user.status != "active":
        raise HTTPException(status.HTTP_403_FORBIDDEN, PASSWORD_CHANGE_REQUIRED)
    return user


CurrentUser = Annotated[UserRead, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> UserRead:
    """Deja pasar solo a un `admin`; a un `farmer` o a un `technician` le responde 403."""
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo un administrador puede hacer esto")
    return user


AdminUser = Annotated[UserRead, Depends(require_admin)]

# Quién mantiene los nodos [PROVISIONAL] (`modelo-datos.md` §12): el técnico de mantenimiento
# hace lo mismo que un admin en el alta y la conexión de nodos, su kit y la salud de sensores,
# el levantamiento de la finca y el servicio climático, y nada más de lo reservado al admin.
NODE_MAINTAINER_ROLES: tuple[RoleName, ...] = ("admin", "technician")


def require_node_maintainer(user: CurrentUser) -> UserRead:
    """Deja pasar a un `admin` o a un `technician`; a un `farmer` le responde 403."""
    if user.role not in NODE_MAINTAINER_ROLES:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Solo un administrador o un técnico puede hacer esto"
        )
    return user


MaintainerUser = Annotated[UserRead, Depends(require_node_maintainer)]
