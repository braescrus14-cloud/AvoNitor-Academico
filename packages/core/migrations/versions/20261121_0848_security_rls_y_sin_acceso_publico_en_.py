"""security: rls y sin acceso publico en supabase

Supabase publica el esquema `public` en su API REST (PostgREST) con los roles `anon` (la
clave pública) y `authenticated`, y por defecto les da permisos sobre cada tabla nueva.
AvoNitor no usa esa API: el core se conecta directo a PostgreSQL como dueño de las tablas.
Esta migración cierra esa puerta:

- Activa RLS en todas las tablas de `public`, sin políticas: un rol que no es el dueño no ve
  ni cambia ninguna fila. El dueño (el usuario de `DATABASE_URL`) no queda sujeto a RLS, así
  que el core sigue igual.
- Quita a `anon` y `authenticated` todos los permisos sobre las tablas y secuencias de
  `public`, y los permisos por defecto, para que una tabla nueva tampoco quede expuesta
  aunque su migración olvide activar RLS.

En un PostgreSQL sin esos roles (la base local de `infra/local/start.sh`) solo activa RLS.

Revision ID: 3aa65bf6111d
Revises: a97f767f49e9
Create Date: 2026-11-21 08:48:17.520282
"""

from collections.abc import Sequence

from alembic import op

revision: str = "3aa65bf6111d"
down_revision: str | None = "a97f767f49e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Roles con los que la API REST de Supabase entra a la base.
PUBLIC_API_ROLES = ("anon", "authenticated")


def _for_each_table(statement: str) -> str:
    """Bloque que ejecuta `statement` (con `%I` en lugar del nombre) en cada tabla de public."""
    return f"""
    DO $$
    DECLARE t record;
    BEGIN
      FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
        EXECUTE format('{statement}', t.tablename);
      END LOOP;
    END $$;
    """


def _for_each_api_role(*statements: str) -> str:
    """Bloque que ejecuta `statements` (con `%I` en lugar del rol) para cada rol que exista."""
    body = "\n".join(f"EXECUTE format('{statement}', r);" for statement in statements)
    roles = ", ".join(f"'{role}'" for role in PUBLIC_API_ROLES)
    return f"""
    DO $$
    DECLARE r text;
    BEGIN
      FOREACH r IN ARRAY ARRAY[{roles}] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
          {body}
        END IF;
      END LOOP;
    END $$;
    """


def upgrade() -> None:
    op.execute(_for_each_table("ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY"))
    op.execute(
        _for_each_api_role(
            "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM %I",
            "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM %I",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM %I",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM %I",
        )
    )


def downgrade() -> None:
    # Vuelve a lo que Supabase da por defecto a un proyecto nuevo.
    op.execute(
        _for_each_api_role(
            "GRANT ALL ON ALL TABLES IN SCHEMA public TO %I",
            "GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO %I",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO %I",
            "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO %I",
        )
    )
    op.execute(_for_each_table("ALTER TABLE public.%I DISABLE ROW LEVEL SECURITY"))
