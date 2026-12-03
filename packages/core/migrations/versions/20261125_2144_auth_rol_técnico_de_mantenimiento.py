"""auth: rol técnico de mantenimiento

Amplía `ck_roles_name` con `technician` [PROVISIONAL]. La fila del rol no se siembra aquí: el
servicio la crea la primera vez que hace falta, como con `farmer` y `admin`.

Revision ID: d1d4b76cbb8d
Revises: c869bcdc8481
Create Date: 2026-11-25 21:44:41.431275
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = 'd1d4b76cbb8d'
down_revision: str | None = 'c869bcdc8481'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Alembic no compara los CHECK: este cambio se escribió a mano.
def upgrade() -> None:
    op.drop_constraint("ck_roles_name", "roles", type_="check")
    op.create_check_constraint(
        "ck_roles_name", "roles", "name IN ('farmer', 'admin', 'technician')"
    )


def downgrade() -> None:
    # No se convierte a nadie: pasar un técnico a `admin` le daría permisos que no tenía y a
    # `farmer` lo dejaría sin fincas. Si hay técnicos, alguien les cambia el rol antes.
    technicians = op.get_bind().scalar(
        sa.text(
            "SELECT count(*) FROM users JOIN roles ON roles.id = users.role_id"
            " WHERE roles.name = 'technician'"
        )
    )
    if technicians:
        raise RuntimeError(
            f"Hay {technicians} usuario(s) con el rol technician: cámbieles el rol antes de"
            " bajar esta migración"
        )
    op.execute("DELETE FROM roles WHERE name = 'technician'")
    op.drop_constraint("ck_roles_name", "roles", type_="check")
    op.create_check_constraint("ck_roles_name", "roles", "name IN ('farmer', 'admin')")
