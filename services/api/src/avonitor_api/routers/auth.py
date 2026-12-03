"""Inicio de sesión, usuario actual y cambio de contraseña. Las reglas las decide el core."""

import time
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from avonitor_api.config import settings
from avonitor_api.deps import SessionDep, SignedInUser
from avonitor_api.login_throttle import LoginThrottle
from avonitor_api.openapi import errors
from avonitor_api.security import create_access_token
from avonitor_core.domains.auth.schemas import MAX_PASSWORD_CHARS, PasswordChange, UserRead
from avonitor_core.domains.auth.service import AuthService, PasswordChangeError

router = APIRouter(prefix="/auth", tags=["auth"])

login_throttle = LoginThrottle()
# Cambiar la contraseña también calcula scrypt sobre la actual: se limita por usuario, con
# las mismas cotas que el inicio de sesión.
password_throttle = LoginThrottle()


class LoginRequest(BaseModel):
    # Un 422 no debe devolver lo que se escribió en la contraseña.
    model_config = ConfigDict(hide_input_in_errors=True)

    email: str = Field(max_length=254)
    password: SecretStr = Field(max_length=MAX_PASSWORD_CHARS)


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserRead
    # Entró con la contraseña temporal: la web le pide cambiarla antes de mostrar nada más.
    password_change_required: bool


@router.post(
    "/login", response_model=LoginResponse, summary="Iniciar sesión", responses=errors(401, 429)
)
def login(data: LoginRequest, session: SessionDep) -> LoginResponse:
    """Devuelve un token de `API_TOKEN_TTL_MIN` minutos. 401 sin decir qué dato falló.

    429 si el correo acumula demasiados fallos recientes (`login_throttle`).
    """
    email = data.email.strip().lower()
    now = time.monotonic()
    retry_after_s = login_throttle.retry_after_s(email, now)
    if retry_after_s:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Demasiados intentos fallidos con este correo. Espere unos minutos.",
            headers={"Retry-After": str(retry_after_s)},
        )
    user = AuthService(session).authenticate(data.email, data.password.get_secret_value())
    if user is None:
        login_throttle.record_failure(email, now)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas")
    login_throttle.reset(email)
    token = create_access_token(
        user.id, settings.signing_key, settings.token_ttl, datetime.now(UTC)
    )
    return LoginResponse(
        access_token=token, user=user, password_change_required=user.status == "invited"
    )


@router.get("/me", response_model=UserRead, summary="Usuario de la sesión", responses=errors(401))
def me(user: SignedInUser) -> UserRead:
    """Usuario del token: la web lo usa para saber si la sesión guardada sigue viva y si
    todavía debe cambiar la contraseña temporal (`status == "invited"`)."""
    return user


@router.post(
    "/password",
    response_model=UserRead,
    summary="Cambiar la contraseña",
    responses=errors(400, 401, 429),
)
def change_password(data: PasswordChange, user: SignedInUser, session: SessionDep) -> UserRead:
    """Cambia la contraseña; un invitado queda activo. 400 si la actual no coincide o si la
    nueva es igual. El token sigue sirviendo.

    429 si el usuario acumula demasiados intentos fallidos recientes (`password_throttle`).
    """
    key = str(user.id)
    now = time.monotonic()
    retry_after_s = password_throttle.retry_after_s(key, now)
    if retry_after_s:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Demasiados intentos fallidos de cambiar la contraseña. Espere unos minutos.",
            headers={"Retry-After": str(retry_after_s)},
        )
    try:
        changed = AuthService(session).change_password(user.id, data)
    except PasswordChangeError as error:
        password_throttle.record_failure(key, now)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    password_throttle.reset(key)
    return changed
