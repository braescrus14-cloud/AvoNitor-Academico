"""Datos de prueba para correr AvoNitor en un equipo de desarrollo (lo llama `start.sh`).

Crea lo que falte, sin tocar lo que ya existe:

- La finca `finca-uts` con dos lotes y sus cultivos, y sus reglas de alerta por defecto.
- Un pozo que riega los dos nodos, para la pantalla de Riego por bomba.
- Los nodos `nodo-01` y `nodo-02`, los mismos que publica el simulador, con coordenadas.
- Dos usuarios ficticios con la contraseña `DEV_PASSWORD`:
  - `admin@example.test`, administrador activo;
  - `agricultor@example.test`, agricultor activo con la finca asignada. Se crea como lo haría
    un admin (invitado, con contraseña temporal) y se le cambia la contraseña, porque la web
    todavía no tiene la pantalla del cambio y un invitado no podría pasar del inicio.

La contraseña está publicada en el repositorio, así que el script se niega a correr si
`DATABASE_URL` no apunta a este equipo. Nunca se usa con datos de personas reales.

    uv run python infra/local/seed.py
"""

import logging
import sys
from datetime import UTC, datetime
from decimal import Decimal

from pydantic import SecretStr
from sqlalchemy.engine import make_url

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.config import settings
from avonitor_core.db import SessionLocal
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.auth.schemas import AdminCreate, PasswordChange, UserCreate
from avonitor_core.domains.auth.service import AuthService, DuplicateUserError
from avonitor_core.domains.devices.schemas import NodeCreate
from avonitor_core.domains.devices.service import DeviceService
from avonitor_core.domains.farms.schemas import CropCreate, FarmCreate, PlotCreate
from avonitor_core.domains.farms.service import FarmNotFoundError, FarmService
from avonitor_core.domains.water.schemas import PumpCreate
from avonitor_core.domains.water.service import WaterService

logger = logging.getLogger(__name__)

DEV_PASSWORD = "clave-de-prueba-123"
# Contraseña temporal del agricultor, que se cambia enseguida por DEV_PASSWORD.
TEMPORARY_PASSWORD = "temporal-de-prueba-123"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}

# Centro de Bucaramanga, la zona del proyecto: la misma referencia que usa el clima.
FARM = FarmCreate(
    mqtt_farm_id="finca-uts",
    name="Finca de prueba",
    municipality="Bucaramanga",
    latitude=Decimal("7.119300"),
    longitude=Decimal("-73.122700"),
)
# Lote, variedad (`ml/configs/irrigation.yaml`) y nodo con sus coordenadas, a unos 60 m entre sí.
LOTS = (
    ("Lote 1", "hass", "nodo-01", Decimal("7.119550"), Decimal("-73.122950")),
    ("Lote 2", "lorena", "nodo-02", Decimal("7.119050"), Decimal("-73.122450")),
)
# Valores de ejemplo de un pozo pequeño de finca; no son de una finca real.
PUMP = {
    "name": "Pozo de prueba",
    "source_kind": "well",
    "source_capacity_l": 12000,
    "max_flow_lpm": 40,
}
ADMIN = ("Administración de prueba", "admin@example.test")
FARMER = ("Agricultor de prueba", "agricultor@example.test")


def is_local(database_url: str) -> bool:
    """Si la base de datos está en este equipo."""
    return make_url(database_url).host in LOCAL_HOSTS


def seed_farm() -> None:
    """La finca, sus lotes con cultivo, un nodo por lote y las reglas de alerta."""
    with SessionLocal() as session:
        farms = FarmService(session)
        try:
            farm = farms.get_farm(FARM.mqtt_farm_id)
        except FarmNotFoundError:
            farm = farms.create_farm(FARM)
            logger.info("Finca creada: %s", farm.mqtt_farm_id)
        plots = {plot.name: plot for plot in farms.list_plots(farm.mqtt_farm_id)}
        devices = DeviceService(session)
        nodes = {node.mqtt_node_id for node in devices.list_nodes(farm.mqtt_farm_id)}
        for lot, variety, node_id, latitude, longitude in LOTS:
            plot = plots.get(lot)
            if plot is None:
                plot = farms.add_plot(farm.mqtt_farm_id, PlotCreate(name=lot))
                farms.add_crop(plot.id, CropCreate(variety=variety))
                logger.info("Lote creado: %s (%s)", lot, variety)
            if node_id not in nodes:
                devices.register_node(
                    NodeCreate(
                        farm_id=farm.id,
                        plot_id=plot.id,
                        mqtt_node_id=node_id,
                        name=node_id,
                        latitude=latitude,
                        longitude=longitude,
                    )
                )
                logger.info("Nodo creado: %s en %s", node_id, lot)
        for rule in AlertService(session).add_default_rules(farm.id):
            logger.info("Regla de alerta creada: %s", rule.name)
        water = WaterService(session)
        if not water.pumps_of([farm.id], datetime.now(UTC)):
            node_ids = [node.id for node in devices.list_nodes(farm.mqtt_farm_id)]
            water.create_pump(farm.id, PumpCreate(**PUMP, node_ids=node_ids), datetime.now(UTC))
            logger.info("Bomba creada: %s", PUMP["name"])


def seed_users() -> None:
    """El administrador y el agricultor, activos, y la finca asignada al agricultor."""
    password = SecretStr(DEV_PASSWORD)
    with SessionLocal() as session:
        auth = AuthService(session)
        try:
            auth.create_admin(AdminCreate(name=ADMIN[0], email=ADMIN[1], password=password))
            logger.info("Usuario creado: %s (admin)", ADMIN[1])
        except DuplicateUserError:
            pass
        try:
            farmer = auth.create_user(
                UserCreate(
                    name=FARMER[0],
                    email=FARMER[1],
                    role="farmer",
                    password=SecretStr(TEMPORARY_PASSWORD),
                    farm_ids=[FARM.mqtt_farm_id],
                )
            )
            auth.change_password(
                farmer.id,
                PasswordChange(
                    current_password=SecretStr(TEMPORARY_PASSWORD), new_password=password
                ),
            )
            logger.info("Usuario creado: %s (farmer)", FARMER[1])
        except DuplicateUserError:
            pass
        farmer = next((user for user in auth.list_users() if user.email == FARMER[1]), None)
        if farmer is not None:
            auth.assign_farm(farmer.id, FARM.mqtt_farm_id)


def main() -> int:
    """Siembra los datos y devuelve el código de salida (0 si quedaron listos)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if not is_local(settings.database_url):
        logger.error(
            "DATABASE_URL no apunta a este equipo (%s): los datos de prueba solo van en una "
            "base local.",
            make_url(settings.database_url).host,
        )
        return 1
    seed_farm()
    seed_users()
    logger.info("Datos de prueba listos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
