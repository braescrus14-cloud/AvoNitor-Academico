"""Tablas del dominio auth: roles, usuarios y acceso a fincas (`modelo-datos.md` §5)."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from avonitor_core.db import Base, TimestampMixin

# `technician` (técnico de mantenimiento) es [PROVISIONAL]: lo pidieron las pruebas con usuarios y
# lo decidió el responsable del desarrollo; la coordinación aún no lo confirma.
ROLES = ("farmer", "admin", "technician")
# `invited` entra con la contraseña temporal del admin y debe cambiarla; `disabled` es un usuario
# borrado que tenía historial (P-27, `modelo-datos.md` §12).
USER_STATUSES = ("active", "invited", "disabled")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Role(Base):
    """Rol global. Solo existen los de `ROLES`; el servicio los crea la primera vez."""

    __tablename__ = "roles"
    __table_args__ = (CheckConstraint(_in("name", ROLES), name="ck_roles_name"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    description: Mapped[str | None] = mapped_column(String(200))


class User(TimestampMixin, Base):
    """Usuario o invitación. La contraseña solo se guarda como hash (`passwords.py`)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(_in("status", USER_STATUSES), name="ck_users_status"),
        # No hay autenticación externa: todo usuario activo entra con contraseña local.
        CheckConstraint(
            "status <> 'active' OR password_hash IS NOT NULL", name="ck_users_active_password"
        ),
        Index("ix_users_role_id", "role_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roles.id"))
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(12), server_default="invited")
    password_hash: Mapped[str | None] = mapped_column(String(255))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# Fuera de la clase porque necesita la columna ya creada: `Ana@x.co` y `ana@x.co` son el mismo.
Index("uq_users_email_lower", func.lower(User.email), unique=True)


class FarmUser(Base):
    """Fincas que ve un `farmer`. Un `admin` o un `technician` ve todas sin filas aquí."""

    __tablename__ = "farm_users"
    __table_args__ = (Index("ix_farm_users_farm_id_user_id", "farm_id", "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    # FK a otro dominio por nombre de tabla (ver `avonitor_core/models.py`).
    farm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("farms.id"), primary_key=True)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
