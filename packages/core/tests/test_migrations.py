"""Las migraciones dejan la base cerrada a la API REST de Supabase.

Necesita un PostgreSQL de verdad (RLS y los permisos no existen en SQLite): se corre con
`AVONITOR_TEST_POSTGRES_URL` apuntando a un servidor local donde el usuario pueda crear bases
y roles, por ejemplo el de `infra/local/start.sh`:

    AVONITOR_TEST_POSTGRES_URL=postgresql+psycopg://avonitor:avonitor-local@127.0.0.1:55432/avonitor

Crea una base desechable, le pone los roles y los permisos por defecto de un proyecto nuevo
de Supabase y la borra al terminar. Nunca la apuntes a Supabase.
"""

import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.engine import Connection, make_url

from avonitor_core.config import settings

SERVER_URL = os.environ.get("AVONITOR_TEST_POSTGRES_URL")
CORE_DIR = Path(__file__).resolve().parents[1]
API_ROLES = ("anon", "authenticated")
# Revisión anterior a `security: rls y sin acceso publico en supabase`.
BEFORE_SECURITY = "a97f767f49e9"
SECURITY = "3aa65bf6111d"

pytestmark = pytest.mark.skipif(
    not SERVER_URL, reason="Sin AVONITOR_TEST_POSTGRES_URL no hay PostgreSQL para migrar"
)


def _supabase_like_database(admin: Connection, name: str) -> None:
    """Base nueva con los roles de la API REST y los permisos que Supabase les da por defecto."""
    admin.execute(text(f'CREATE DATABASE "{name}"'))
    for role in API_ROLES:
        exists = admin.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role})
        if exists.first() is None:
            admin.execute(text(f"CREATE ROLE {role} NOLOGIN"))


@pytest.fixture
def database_url(monkeypatch) -> Iterator[str]:
    """URL de una base desechable con permisos de Supabase; `settings` apunta a ella."""
    server = make_url(SERVER_URL)
    name = f"avonitor_test_{uuid.uuid4().hex[:8]}"
    admin_engine = create_engine(server, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as admin:
        _supabase_like_database(admin, name)
    url = server.set(database=name).render_as_string(hide_password=False)
    with _connect(url) as connection:
        for role in API_ROLES:
            connection.execute(
                text(f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO {role}")
            )
            connection.execute(text(f"GRANT USAGE ON SCHEMA public TO {role}"))
    monkeypatch.setattr(settings, "database_url", url)
    yield url
    with admin_engine.connect() as admin:
        admin.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    admin_engine.dispose()


@contextmanager
def _connect(url: str) -> Iterator[Connection]:
    """Conexión en una transacción; cierra el motor al salir para no dejar conexiones vivas."""
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            yield connection
    finally:
        engine.dispose()


def _alembic() -> Config:
    config = Config(str(CORE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(CORE_DIR / "migrations"))
    return config


def _tables_without_rls(connection: Connection) -> list[str]:
    return list(
        connection.execute(
            text(
                "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace "
                "AND relkind = 'r' AND NOT relrowsecurity ORDER BY relname"
            )
        ).scalars()
    )


def _api_grants(connection: Connection) -> list[tuple[str, str, str]]:
    return list(
        connection.execute(
            text(
                "SELECT grantee, table_name, privilege_type FROM information_schema."
                "role_table_grants WHERE table_schema = 'public' AND grantee IN :roles"
            ).bindparams(bindparam("roles", value=API_ROLES, expanding=True))
        ).tuples()
    )


def test_head_enables_rls_and_revokes_the_public_api(database_url):
    command.upgrade(_alembic(), "head")
    with _connect(database_url) as connection:
        assert _tables_without_rls(connection) == []
        assert _api_grants(connection) == []
        # Una tabla que una migración futura cree sin RLS tampoco queda expuesta.
        connection.execute(text("CREATE TABLE public.future_table (id int)"))
        assert _api_grants(connection) == []


def test_tables_created_after_the_security_migration_get_rls(database_url):
    # Así llegó Supabase: con la migración de seguridad ya aplicada, las de riego y alertas
    # crean tablas que nacen sin RLS; la revisión que une las ramas tiene que activarla.
    command.upgrade(_alembic(), SECURITY)
    command.upgrade(_alembic(), "head")
    with _connect(database_url) as connection:
        assert _tables_without_rls(connection) == []
        assert _api_grants(connection) == []


def test_downgrade_restores_supabase_defaults(database_url):
    command.upgrade(_alembic(), "head")
    command.downgrade(_alembic(), BEFORE_SECURITY)
    with _connect(database_url) as connection:
        assert "users" in _tables_without_rls(connection)
        assert ("anon", "users", "SELECT") in _api_grants(connection)
