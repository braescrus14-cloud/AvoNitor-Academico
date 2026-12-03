"""Comando para dar a una finca las reglas de alerta por defecto (`defaults.py`):

    uv run --package avonitor-core avonitor-alert-rules finca-uts
    uv run --package avonitor-core avonitor-alert-rules          # todas las fincas

Solo crea las que faltan: no duplica reglas ni cambia un umbral ya ajustado.
"""

import argparse
import sys

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService


def main(argv: list[str] | None = None) -> int:
    """Crea las reglas que faltan y devuelve el código de salida (0 si salió bien)."""
    parser = argparse.ArgumentParser(description="Reglas de alerta por defecto de AvoNitor.")
    parser.add_argument("farm", nargs="?", help="Identificador MQTT de la finca (todas si falta)")
    args = parser.parse_args(argv)
    with SessionLocal() as session:
        farms = FarmService(session)
        try:
            targets = [farms.get_farm(args.farm)] if args.farm else farms.list_farms()
        except FarmNotFoundError as error:
            print(error, file=sys.stderr)
            return 1
        alerts = AlertService(session)
        for farm in targets:
            created = alerts.add_default_rules(farm.id)
            names = ", ".join(rule.name for rule in created) or "ya las tenía"
            print(f"{farm.mqtt_farm_id}: {names}")
    return 0


def run() -> None:
    sys.exit(main())
