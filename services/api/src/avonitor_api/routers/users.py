"""Usuarios del sistema, solo para un `admin`. Estados, historial y último admin: el core."""

import uuid

from fastapi import APIRouter, HTTPException, Response, status

from avonitor_api.deps import AdminUser, SessionDep
from avonitor_api.openapi import errors
from avonitor_core.domains.auth.schemas import UserCreate, UserFarmsUpdate, UserRead, UserUpdate
from avonitor_core.domains.auth.service import (
    AdminFarmsError,
    AuthService,
    DuplicateUserError,
    FarmsRequiredError,
    LastAdminError,
    UserNotFoundError,
)
from avonitor_core.domains.farms.service import FarmNotFoundError

router = APIRouter(prefix="/users", tags=["users"])


class UserResponse(UserRead):
    """Usuario con las fincas que tiene asignadas (`mqtt_farm_id`). Un `admin` ve todas sin
    asignación, así que la suya suele venir vacía."""

    farm_ids: list[str]


def with_farms(auth: AuthService, users: list[UserRead]) -> list[UserResponse]:
    farms = auth.assigned_farms(user.id for user in users)
    return [UserResponse(**user.model_dump(), farm_ids=farms[user.id]) for user in users]


@router.get(
    "", response_model=list[UserResponse], summary="Listar usuarios", responses=errors(401, 403)
)
def list_users(_: AdminUser, session: SessionDep) -> list[UserResponse]:
    """Activos e invitados, por nombre, con sus fincas. Un usuario desactivado no aparece."""
    auth = AuthService(session)
    return with_farms(auth, auth.list_users())


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un usuario con contraseña temporal",
    responses=errors(400, 401, 403, 409),
)
def create_user(data: UserCreate, _: AdminUser, session: SessionDep) -> UserResponse:
    """Crea al usuario `invited` con la contraseña temporal que le entrega el admin y acceso a
    `farm_ids` (P-29). 422 si un agricultor no trae fincas o un admin trae alguna; 400 si una
    finca no existe; 409 si el correo ya existe."""
    auth = AuthService(session)
    try:
        user = auth.create_user(data)
    except DuplicateUserError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return with_farms(auth, [user])[0]


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Editar un usuario",
    responses=errors(400, 401, 403, 404, 409),
)
def update_user(
    user_id: uuid.UUID, data: UserUpdate, _: AdminUser, session: SessionDep
) -> UserResponse:
    """Cambia el nombre, el correo, el rol o las fincas; lo que no venga queda igual. Al pasar
    a `admin` pierde las fincas asignadas. 422 sin nada que cambiar; 400 si una finca no
    existe o si pasa a agricultor sin fincas; 404 si no existe o está desactivado; 409 si el
    correo es de otro, si es el único admin activo y se le quita el rol, o si queda admin con
    fincas."""
    auth = AuthService(session)
    try:
        user = auth.update_user(user_id, data)
    except UserNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except (DuplicateUserError, LastAdminError, AdminFarmsError) as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except (FarmNotFoundError, FarmsRequiredError) as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return with_farms(auth, [user])[0]


@router.put(
    "/{user_id}/farms",
    response_model=UserResponse,
    summary="Cambiar las fincas de un agricultor",
    responses=errors(400, 401, 403, 404, 409),
)
def set_user_farms(
    user_id: uuid.UUID, data: UserFarmsUpdate, _: AdminUser, session: SessionDep
) -> UserResponse:
    """Reemplaza sus fincas (P-29); las que no vengan dejan de verse de inmediato. 422 si la
    lista está vacía; 400 si una finca no existe; 404 si el usuario no existe o está
    desactivado; 409 si es admin, porque ya ve todas."""
    auth = AuthService(session)
    try:
        auth.set_farms(user_id, data)
    except UserNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except AdminFarmsError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except FarmNotFoundError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    return with_farms(auth, [auth.get_signed_in_user(user_id)])[0]


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Quitar o desactivar un usuario",
    responses=errors(401, 403, 404, 409),
)
def remove_user(user_id: uuid.UUID, _: AdminUser, session: SessionDep) -> Response:
    """Lo borra o, si tiene historial, lo desactiva; para la web los dos son 204. 404 si no
    existe y 409 si es el único admin activo."""
    try:
        AuthService(session).remove_user(user_id)
    except UserNotFoundError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except LastAdminError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
