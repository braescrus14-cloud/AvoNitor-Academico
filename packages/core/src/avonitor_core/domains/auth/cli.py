"""Comando para crear un administrador desde la terminal:

    uv run --package avonitor-core avonitor-create-admin --name "Ana Pérez" --email ana@finca.co

La contraseña se pide sin eco con `getpass`: nunca va en los argumentos (quedaría en el
historial de la terminal) ni en el log.
"""

import argparse
import getpass
import sys

from pydantic import ValidationError

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService, DuplicateUserError


def main(argv: list[str] | None = None) -> int:
    """Crea el administrador y devuelve el código de salida (0 si se creó)."""
    parser = argparse.ArgumentParser(description="Crea un administrador de AvoNitor.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args(argv)
    password = getpass.getpass("Contraseña: ")
    if getpass.getpass("Repite la contraseña: ") != password:
        print("Las contraseñas no coinciden.", file=sys.stderr)
        return 1
    try:
        data = AdminCreate(name=args.name, email=args.email, password=password)
        with SessionLocal() as session:
            user = AuthService(session).create_admin(data)
    except ValidationError as error:
        # Sin el valor: el error de la contraseña lo incluiría en claro.
        fields = ", ".join(str(e["loc"][0]) for e in error.errors(include_input=False))
        print(f"Datos inválidos en: {fields}. {error.errors()[0]['msg']}", file=sys.stderr)
        return 1
    except DuplicateUserError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Administrador creado: {user.email}")
    return 0


def run() -> None:
    sys.exit(main())
