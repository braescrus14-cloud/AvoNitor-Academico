"""Lo que entra y sale del dominio auth. Ningún esquema de salida lleva la contraseña."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, SecretStr, model_validator

RoleName = Literal["farmer", "admin", "technician"]
# Roles que ven todas las fincas sin asignación en `farm_users` (P-29). El técnico de
# mantenimiento está aquí porque revisa nodos de cualquier finca [PROVISIONAL].
ALL_FARMS_ROLES: tuple[RoleName, ...] = ("admin", "technician")
# Por qué a esos roles no se les asignan fincas, para el mensaje de error.
ALL_FARMS_MESSAGES: dict[RoleName, str] = {
    "admin": "Un administrador ve todas las fincas: no se le asignan",
    "technician": "Un técnico de mantenimiento ve todas las fincas: no se le asignan",
}
UserStatus = Literal["active", "invited", "disabled"]
# NIST SP 800-63B pide al menos 8 caracteres y permitir frases largas.
MIN_PASSWORD_CHARS = 8
MAX_PASSWORD_CHARS = 128
# Validación de forma, no de entrega: el correo de invitación es el que confirma que existe.
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
# Tope de fincas en un alta: un agricultor trabaja en pocas; evita listas sin fin.
MAX_FARMS_PER_USER = 50
# Identificador público de una finca (`farms.mqtt_farm_id`, VARCHAR(40)).
FarmPublicId = Annotated[str, Field(min_length=1, max_length=40)]


def _normalize_email(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


# El correo se compara sin mayúsculas ni espacios (`uq_users_email_lower`).
Email = Annotated[
    str, BeforeValidator(_normalize_email), Field(max_length=254, pattern=EMAIL_PATTERN)
]


class UserCreate(BaseModel):
    """Usuario que crea un administrador con una contraseña temporal (P-27).

    El administrador se la entrega en persona; no hay correo de invitación. Queda `invited`
    hasta que la cambie en su primer inicio de sesión.
    """

    model_config = ConfigDict(hide_input_in_errors=True)

    name: str = Field(min_length=1, max_length=150)
    email: Email
    role: RoleName
    password: SecretStr = Field(min_length=MIN_PASSWORD_CHARS, max_length=MAX_PASSWORD_CHARS)
    farm_ids: list[FarmPublicId] = Field(default_factory=list, max_length=MAX_FARMS_PER_USER)

    @model_validator(mode="after")
    def _farms_match_the_role(self) -> "UserCreate":
        # P-29: un `farmer` solo ve las fincas asignadas; sin ninguna, la app le queda vacía.
        # Un `admin` o un `technician` ve todas, así que una asignación no le cambiaría nada y
        # confundiría.
        if self.role == "farmer" and not self.farm_ids:
            raise ValueError("Un agricultor necesita al menos una finca")
        if self.role in ALL_FARMS_ROLES and self.farm_ids:
            raise ValueError(ALL_FARMS_MESSAGES[self.role])
        self.farm_ids = list(dict.fromkeys(self.farm_ids))
        return self


class UserFarmsUpdate(BaseModel):
    """Fincas que tendrá un agricultor en adelante; reemplazan a las que tenía (P-29)."""

    farm_ids: list[FarmPublicId] = Field(min_length=1, max_length=MAX_FARMS_PER_USER)

    @model_validator(mode="after")
    def _without_repeated(self) -> "UserFarmsUpdate":
        self.farm_ids = list(dict.fromkeys(self.farm_ids))
        return self


class UserUpdate(BaseModel):
    """Cambios que hace un administrador a un usuario; lo que no venga no cambia.

    Pasar a `admin` o `technician` le quita las fincas asignadas (ve todas); pasar a `farmer` exige
    `farm_ids`. Esas reglas dependen del rol que ya tiene, así que las revisa el servicio.
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=150)
    email: Email | None = None
    role: RoleName | None = None
    farm_ids: list[FarmPublicId] | None = Field(
        default=None, min_length=1, max_length=MAX_FARMS_PER_USER
    )

    @model_validator(mode="after")
    def _something_to_change(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError("No hay nada que cambiar")
        if self.farm_ids is not None:
            self.farm_ids = list(dict.fromkeys(self.farm_ids))
        return self


class AdminCreate(BaseModel):
    """Primer administrador, creado desde la terminal con su contraseña."""

    # Un error de validación no debe mostrar lo que se escribió: podría ser la contraseña.
    model_config = ConfigDict(hide_input_in_errors=True)

    name: str = Field(min_length=1, max_length=150)
    email: Email
    password: SecretStr = Field(min_length=MIN_PASSWORD_CHARS, max_length=MAX_PASSWORD_CHARS)


class PasswordChange(BaseModel):
    """Cambio de contraseña: el invitado lo hace en su primer inicio de sesión (P-27)."""

    model_config = ConfigDict(hide_input_in_errors=True)

    current_password: SecretStr = Field(max_length=MAX_PASSWORD_CHARS)
    new_password: SecretStr = Field(min_length=MIN_PASSWORD_CHARS, max_length=MAX_PASSWORD_CHARS)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    role: RoleName
    status: UserStatus
    last_login_at: datetime | None
