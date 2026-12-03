"""auth: estado disabled para usuarios con historial

Revision ID: 92bd229516c9
Revises: 222c1eac3b54
Create Date: 2026-11-19 17:35:01.902043
"""
from collections.abc import Sequence

from alembic import op


revision: str = '92bd229516c9'
down_revision: str | None = '222c1eac3b54'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# Alembic no compara los CHECK: este cambio se escribió a mano.
def upgrade() -> None:
    op.drop_constraint("ck_users_status", "users", type_="check")
    op.create_check_constraint(
        "ck_users_status", "users", "status IN ('active', 'invited', 'disabled')"
    )


def downgrade() -> None:
    # Antes de esta revisión un `invited` sin contraseña tampoco puede entrar: es lo más
    # parecido a `disabled` que acepta el CHECK anterior.
    op.execute("UPDATE users SET status = 'invited' WHERE status = 'disabled'")
    op.drop_constraint("ck_users_status", "users", type_="check")
    op.create_check_constraint("ck_users_status", "users", "status IN ('active', 'invited')")
