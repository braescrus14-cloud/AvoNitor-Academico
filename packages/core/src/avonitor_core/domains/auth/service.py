"""Casos de uso de usuarios, inicio de sesión y acceso a fincas."""

import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from functools import cache
from typing import Literal

from sqlalchemy.orm import Session

from avonitor_core.domains.farms.schemas import FarmRead
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService

from . import passwords
from .models import FarmUser, Role, User
from .repository import AuthRepository
from .schemas import (
    ALL_FARMS_MESSAGES,
    ALL_FARMS_ROLES,
    AdminCreate,
    PasswordChange,
    RoleName,
    UserCreate,
    UserFarmsUpdate,
    UserRead,
    UserUpdate,
)

ROLE_DESCRIPTIONS: dict[RoleName, str] = {
    "farmer": "Administrador agrícola: supervisa el cultivo de sus fincas",
    "admin": "Administrador del sistema: además gestiona usuarios, sensores y servicios",
    # [PROVISIONAL] Qué rutas usa el técnico lo decide la API, en los permisos de cada una.
    "technician": "Técnico de mantenimiento: da de alta y revisa los nodos de todas las fincas",
}


class UserNotFoundError(LookupError):
    """No existe un usuario activo con ese identificador."""


class DuplicateUserError(ValueError):
    """Ya existe un usuario con ese correo."""


class LastAdminError(ValueError):
    """Quitar a este usuario dejaría el sistema sin un administrador activo."""


class AmbiguousFarmError(LookupError):
    """El usuario ve varias fincas y no dijo cuál."""


class AdminFarmsError(ValueError):
    """A un administrador o a un técnico no se le asignan fincas: ya las ve todas."""


class FarmsRequiredError(ValueError):
    """Un agricultor necesita al menos una finca: sin ninguna, la app le queda vacía (P-29)."""


class PasswordChangeError(ValueError):
    """La contraseña actual no coincide o la nueva es igual a ella."""


# Pueden iniciar sesión: el invitado entra con la contraseña temporal solo para cambiarla.
SIGNED_IN_STATUSES = ("active", "invited")


@cache
def _dummy_hash() -> str:
    # Se calcula una vez y se usa cuando el correo no existe, para que la respuesta tarde
    # lo mismo y no revele qué correos están registrados.
    return passwords.hash_password("contraseña-que-nunca-coincide")


# Qué pasó al quitar a un usuario: se borró o, por tener historial, se desactivó.
RemovalOutcome = Literal["deleted", "disabled"]


class AuthService:
    """Única puerta de entrada al dominio auth."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = AuthRepository(session)

    def create_admin(self, data: AdminCreate) -> UserRead:
        """Crea un administrador activo con contraseña. Lo usa el comando de la terminal."""
        if self.repository.get_user_by_email(data.email) is not None:
            raise DuplicateUserError(f"Ya existe un usuario con el correo {data.email!r}")
        user = User(
            role_id=self._role("admin").id,
            name=data.name,
            email=data.email,
            status="active",
            password_hash=passwords.hash_password(data.password.get_secret_value()),
        )
        return self._read(self.repository.add(user))

    def create_user(self, data: UserCreate) -> UserRead:
        """Crea un usuario `invited` con la contraseña temporal que le da el admin (P-27), con
        acceso a las fincas de `farm_ids` (P-29).

        Lanza `DuplicateUserError` si el correo existe, aunque sea de un usuario desactivado, y
        `FarmNotFoundError` si una finca no existe; en los dos casos no crea nada.
        """
        if self.repository.get_user_by_email(data.email) is not None:
            raise DuplicateUserError(f"Ya existe un usuario con el correo {data.email!r}")
        farms = FarmService(self.session)
        farm_ids = [farms.get_farm(public_id).id for public_id in data.farm_ids]
        user = User(
            role_id=self._role(data.role).id,
            name=data.name,
            email=data.email,
            status="invited",
            password_hash=passwords.hash_password(data.password.get_secret_value()),
        )
        return self._read(self.repository.add_user_with_farms(user, farm_ids))

    def list_users(self) -> list[UserRead]:
        """Usuarios activos e invitados, por nombre. Los desactivados ya no aparecen."""
        return [self._read(user) for user in self.repository.list_users_except("disabled")]

    def get_user_by_email(self, email: str) -> UserRead:
        """Usuario por su correo. Lanza `UserNotFoundError`."""
        user = self.repository.get_user_by_email(email.strip())
        if user is None:
            raise UserNotFoundError(f"No existe un usuario con el correo {email.strip()!r}")
        return self._read(user)

    def assigned_farms(self, user_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
        """Fincas asignadas a cada usuario, por su identificador público y en orden. Un
        `admin` o un `technician` suele no tener ninguna: ve todas sin asignación."""
        public_ids = {farm.id: farm.mqtt_farm_id for farm in FarmService(self.session).list_farms()}
        return {
            user_id: sorted(public_ids[farm_id] for farm_id in self.repository.farm_ids_of(user_id))
            for user_id in set(user_ids)
        }

    def user_names(self, user_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
        """Nombre de cada usuario, también de los desactivados: su autoría se conserva (P-27)."""
        users = (self.repository.get_user(user_id) for user_id in set(user_ids))
        return {user.id: user.name for user in users if user is not None}

    def remove_user(self, user_id: uuid.UUID) -> RemovalOutcome:
        """Borra al usuario; si tiene historial, lo desactiva (P-27).

        El historial son las filas de otros dominios que lo citan (riegos, reportes, lecturas
        manuales): no se pueden borrar sin perder quién hizo qué. Un desactivado no entra ni
        aparece en la lista. Lanza `UserNotFoundError` y `LastAdminError`.
        """
        user = self.repository.get_user(user_id)
        if user is None or user.status == "disabled":
            raise UserNotFoundError(f"No existe el usuario {user_id}")
        if self._is_last_active_admin(user):
            raise LastAdminError("No se puede quitar al único administrador activo")
        # El acceso a fincas no es historial: se quita en los dos casos.
        self.repository.remove_farm_access(user.id)
        if self.repository.delete_unless_referenced(user):
            return "deleted"
        user.status = "disabled"
        user.password_hash = None
        self.repository.save()
        return "disabled"

    def authenticate(self, email: str, password: str) -> UserRead | None:
        """Devuelve el usuario si el correo y la contraseña coinciden. No dice qué falló.

        Un invitado entra con su contraseña temporal; quien lo atienda debe pedirle que la
        cambie (`status == "invited"`). Un desactivado no entra.
        """
        user = self.repository.get_user_by_email(email.strip())
        stored = user.password_hash if user is not None else None
        matches = passwords.verify_password(password, stored or _dummy_hash())
        if user is None or stored is None or user.status not in SIGNED_IN_STATUSES or not matches:
            return None
        user.last_login_at = datetime.now(UTC)
        self.repository.save()
        return self._read(user)

    def get_signed_in_user(self, user_id: uuid.UUID) -> UserRead:
        """Dueño de un token, activo o invitado. Lanza `UserNotFoundError` si ya no puede entrar."""
        user = self.repository.get_user(user_id)
        if user is None or user.status not in SIGNED_IN_STATUSES:
            raise UserNotFoundError(f"No existe un usuario que pueda entrar {user_id}")
        return self._read(user)

    def change_password(self, user_id: uuid.UUID, data: PasswordChange) -> UserRead:
        """Cambia la contraseña y deja activo a un invitado (P-27).

        Pide la actual para que una sesión olvidada abierta no baste. Lanza
        `PasswordChangeError` si no coincide o si la nueva es la misma.
        """
        user = self.repository.get_user(user_id)
        if user is None or user.status not in SIGNED_IN_STATUSES:
            raise UserNotFoundError(f"No existe un usuario que pueda entrar {user_id}")
        current = data.current_password.get_secret_value()
        new = data.new_password.get_secret_value()
        if not passwords.verify_password(current, user.password_hash or _dummy_hash()):
            raise PasswordChangeError("La contraseña actual no coincide")
        if new == current:
            raise PasswordChangeError("La contraseña nueva debe ser distinta de la actual")
        user.password_hash = passwords.hash_password(new)
        user.status = "active"
        self.repository.save()
        return self._read(user)

    def assign_farm(self, user_id: uuid.UUID, mqtt_farm_id: str) -> None:
        """Da acceso a una finca. Repetirlo no hace nada. Lanza `FarmNotFoundError`."""
        farm = FarmService(self.session).get_farm(mqtt_farm_id)
        if self.repository.get_user(user_id) is None:
            raise UserNotFoundError(f"No existe el usuario {user_id}")
        if self.repository.get_farm_user(user_id, farm.id) is None:
            self.repository.add(FarmUser(user_id=user_id, farm_id=farm.id))

    def set_farms(self, user_id: uuid.UUID, data: UserFarmsUpdate) -> list[str]:
        """Reemplaza las fincas de un agricultor y devuelve las nuevas, en orden (P-29).

        Pierde de inmediato las que no estén: su próxima consulta ya no las ve. Lanza
        `UserNotFoundError` si no existe o está desactivado, `AdminFarmsError` si ve todas las
        fincas (`admin` o `technician`) y
        `FarmNotFoundError` si una finca no existe; en esos casos no cambia nada.
        """
        user = self.repository.get_user(user_id)
        if user is None or user.status == "disabled":
            raise UserNotFoundError(f"No existe el usuario {user_id}")
        role = self.repository.get_role_by_id(user.role_id).name
        if role in ALL_FARMS_ROLES:
            raise AdminFarmsError(ALL_FARMS_MESSAGES[role])
        farms = FarmService(self.session)
        chosen = [farms.get_farm(public_id) for public_id in data.farm_ids]
        self.repository.replace_farm_access(user.id, [farm.id for farm in chosen])
        return sorted(farm.mqtt_farm_id for farm in chosen)

    def update_user(self, user_id: uuid.UUID, data: UserUpdate) -> UserRead:
        """Cambia el nombre, el correo, el rol o las fincas de un usuario; lo demás queda igual.

        Al pasar a `admin` o `technician` pierde las fincas asignadas, porque ve todas. Lanza:

        - `UserNotFoundError` si no existe o está desactivado;
        - `DuplicateUserError` si el correo es de otro usuario;
        - `LastAdminError` si se le quita el rol al único administrador activo;
        - `FarmsRequiredError` si pasa a `farmer` sin fincas;
        - `AdminFarmsError` si queda `admin` o `technician` con fincas;
        - `FarmNotFoundError` si una finca no existe.

        En todos esos casos no cambia nada.
        """
        user = self.repository.get_user(user_id)
        if user is None or user.status == "disabled":
            raise UserNotFoundError(f"No existe el usuario {user_id}")
        current_role = self.repository.get_role_by_id(user.role_id).name
        new_role = data.role or current_role
        if data.email is not None:
            owner = self.repository.get_user_by_email(data.email)
            if owner is not None and owner.id != user.id:
                raise DuplicateUserError(f"Ya existe un usuario con el correo {data.email!r}")
        if current_role == "admin" and new_role != "admin" and self._is_last_active_admin(user):
            raise LastAdminError("No se puede quitar el rol al único administrador activo")
        if new_role in ALL_FARMS_ROLES and data.farm_ids:
            raise AdminFarmsError(ALL_FARMS_MESSAGES[new_role])
        if current_role in ALL_FARMS_ROLES and new_role == "farmer" and not data.farm_ids:
            raise FarmsRequiredError("Un agricultor necesita al menos una finca")
        farms = FarmService(self.session)
        chosen = [farms.get_farm(public_id) for public_id in data.farm_ids or []]

        if data.name is not None:
            user.name = data.name
        if data.email is not None:
            user.email = data.email
        if new_role != current_role:
            user.role_id = self._role(new_role).id
        if new_role in ALL_FARMS_ROLES:
            self.repository.remove_farm_access(user.id)
            self.repository.save()
        elif chosen:
            self.repository.replace_farm_access(user.id, [farm.id for farm in chosen])
        else:
            self.repository.save()
        return self._read(user)

    def visible_farms(self, user: UserRead, mqtt_farm_id: str | None = None) -> list[FarmRead]:
        """Fincas que el usuario puede ver: todas si es `admin` o `technician`; las asignadas si
        es `farmer`.

        Con `mqtt_farm_id`, solo esa. Lanza `FarmNotFoundError` igual si no existe o si el
        usuario no la ve, para que la API no revele que existe (404).
        """
        farms = FarmService(self.session).list_farms()
        if user.role not in ALL_FARMS_ROLES:
            assigned = set(self.repository.farm_ids_of(user.id))
            farms = [farm for farm in farms if farm.id in assigned]
        if mqtt_farm_id is None:
            return farms
        chosen = [farm for farm in farms if farm.mqtt_farm_id == mqtt_farm_id]
        if not chosen:
            raise FarmNotFoundError(f"No existe la finca {mqtt_farm_id!r}")
        return chosen

    def visible_farm(self, user: UserRead, mqtt_farm_id: str | None) -> FarmRead:
        """Una finca del usuario. Sin `mqtt_farm_id`, la única que ve.

        Lanza `FarmNotFoundError` si no la ve o no tiene ninguna, y `AmbiguousFarmError` si
        ve varias y no dijo cuál.
        """
        farms = self.visible_farms(user, mqtt_farm_id)
        if not farms:
            raise FarmNotFoundError("El usuario no tiene fincas asignadas")
        if len(farms) > 1:
            raise AmbiguousFarmError("Hay varias fincas: indique farm_id")
        return farms[0]

    def can_access_farm(self, user: UserRead, farm_id: uuid.UUID) -> bool:
        """Un `admin` o un `technician` ve todas las fincas; un `farmer`, solo las asignadas."""
        if user.role in ALL_FARMS_ROLES:
            return True
        return self.repository.get_farm_user(user.id, farm_id) is not None

    def _is_last_active_admin(self, user: User) -> bool:
        # Un admin invitado todavía no administra nada: no cuenta para este mínimo.
        role = self.repository.get_role_by_id(user.role_id)
        if user.status != "active" or role.name != "admin":
            return False
        return self.repository.count_users_with_role(role.id, "active") <= 1

    def _role(self, name: RoleName) -> Role:
        # Los roles son fijos; se crean la primera vez que hacen falta, sin semilla aparte.
        role = self.repository.get_role(name)
        if role is None:
            role = self.repository.add(Role(name=name, description=ROLE_DESCRIPTIONS[name]))
        return role

    def _read(self, user: User) -> UserRead:
        role = self.repository.get_role_by_id(user.role_id)
        return UserRead(
            id=user.id,
            name=user.name,
            email=user.email,
            role=role.name,
            status=user.status,
            last_login_at=user.last_login_at,
        )
