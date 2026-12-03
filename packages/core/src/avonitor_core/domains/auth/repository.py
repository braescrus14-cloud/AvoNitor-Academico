"""Consultas del dominio auth."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import FarmUser, Role, User


class AuthRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_role(self, name: str) -> Role | None:
        return self.session.scalar(select(Role).where(Role.name == name))

    def get_role_by_id(self, role_id: uuid.UUID) -> Role | None:
        return self.session.get(Role, role_id)

    def get_user(self, user_id: uuid.UUID) -> User | None:
        return self.session.get(User, user_id)

    def get_user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(func.lower(User.email) == email.lower()))

    def list_users_except(self, status: str) -> list[User]:
        query = select(User).where(User.status != status).order_by(User.name, User.email)
        return list(self.session.scalars(query))

    def count_users_with_role(self, role_id: uuid.UUID, status: str | None = None) -> int:
        query = select(func.count()).select_from(User).where(User.role_id == role_id)
        if status is not None:
            query = query.where(User.status == status)
        return self.session.scalar(query) or 0

    def farm_ids_of(self, user_id: uuid.UUID) -> list[uuid.UUID]:
        query = select(FarmUser.farm_id).where(FarmUser.user_id == user_id)
        return list(self.session.scalars(query))

    def get_farm_user(self, user_id: uuid.UUID, farm_id: uuid.UUID) -> FarmUser | None:
        return self.session.get(FarmUser, (user_id, farm_id))

    def add_user_with_farms(self, user: User, farm_ids: list[uuid.UUID]) -> User:
        """Guarda al usuario y su acceso a esas fincas en un solo commit."""
        self.session.add(user)
        self.session.flush()
        self.session.add_all(FarmUser(user_id=user.id, farm_id=farm_id) for farm_id in farm_ids)
        self.session.commit()
        self.session.refresh(user)
        return user

    def replace_farm_access(self, user_id: uuid.UUID, farm_ids: list[uuid.UUID]) -> None:
        """Deja al usuario con acceso solo a esas fincas, en un solo commit."""
        self.remove_farm_access(user_id)
        self.session.add_all(FarmUser(user_id=user_id, farm_id=farm_id) for farm_id in farm_ids)
        self.session.commit()

    def add(self, entity: Role | User | FarmUser) -> Role | User | FarmUser:
        self.session.add(entity)
        self.session.commit()
        self.session.refresh(entity)
        return entity

    def remove_farm_access(self, user_id: uuid.UUID) -> None:
        self.session.execute(delete(FarmUser).where(FarmUser.user_id == user_id))

    def delete_unless_referenced(self, user: User) -> bool:
        """Borra al usuario si ninguna fila de otra tabla lo cita. Si alguna lo cita, la FK
        (`ON DELETE RESTRICT`) lo impide: se deshace solo el borrado y devuelve `False`."""
        try:
            with self.session.begin_nested():
                self.session.delete(user)
                # Dentro del punto de guardado, para que el error lo deshaga solo a él.
                self.session.flush()
        except IntegrityError:
            return False
        self.session.commit()
        return True

    def save(self) -> None:
        self.session.commit()
