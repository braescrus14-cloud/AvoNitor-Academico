"""security: une ramas y activa rls en alertas

La migración de seguridad (`3aa65bf6111d`) y la de envío de órdenes de riego
(`c30c228e05ba`) salieron de la misma revisión, así que `alembic upgrade head` veía dos
cabezas. Esta revisión las une.

Además activa RLS en `alerts`: en una base que ya tenía la migración de seguridad (como la
de Supabase), la tabla nace sin permisos para `anon` y `authenticated` pero sin RLS. En una
base nueva puede que ya la tenga activa; volver a activarla no cambia nada.

Revision ID: ff0f3bda4e8c
Revises: 3aa65bf6111d, 991ffb46c18c
Create Date: 2026-11-21 10:36:00.365006
"""

from collections.abc import Sequence

from alembic import op

revision: str = "ff0f3bda4e8c"
down_revision: str | Sequence[str] | None = ("3aa65bf6111d", "991ffb46c18c")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE public.alerts ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.execute("ALTER TABLE public.alerts DISABLE ROW LEVEL SECURITY")
