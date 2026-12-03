"""Comando para dar de alta una finca, sus lotes y sus nodos, y dar acceso a un usuario:

    avonitor-farm create finca-uts --name "Finca UTS" --municipality "Piedecuesta, Santander" \\
        --latitude 7.0811 --longitude -73.0498
    avonitor-farm add-plot finca-uts "Lote norte" --area-ha 1.5 --variety Hass
    avonitor-farm add-node finca-uts "Lote norte" nodo-lab-01 --name "Nodo 01" \\
        --latitude 7.0813 --longitude -73.0501
    avonitor-farm assign agricultor@finca.co finca-uts
    avonitor-farm list

El administrador también lo hace desde la web (Sistema › Fincas y nodos), que llama a la API y
esta a las mismas funciones `new_farm`, `new_plot` y `new_node` de este módulo (y a
`edit_node` para cambiar un nodo ya registrado). Vive fuera de
`domains/` porque usa cuatro dominios (farms, devices, alerts y auth) y ninguno de ellos puede
depender de todos los demás (`docs/arquitectura/dominios.md`).

`create` también da a la finca las reglas de alerta por defecto, como `avonitor-alert-rules`.
El identificador de la finca y el del nodo son los de los tópicos MQTT: tienen que coincidir
con los que se configuran en el portal del nodo.
"""

import argparse
import sys
from datetime import datetime
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy.orm import Session

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.auth.service import AuthService, UserNotFoundError
from avonitor_core.domains.devices.schemas import NodeCreate, NodeRead, NodeUpdate
from avonitor_core.domains.devices.service import DeviceService, InvalidNodeError
from avonitor_core.domains.farms.schemas import (
    CropCreate,
    FarmCreate,
    FarmRead,
    PlotCreate,
    PlotRead,
    PlotUpdate,
)
from avonitor_core.domains.farms.service import (
    DuplicateFarmError,
    FarmNotFoundError,
    FarmService,
)
from avonitor_core.domains.irrigation.commands import FARM_TIMEZONE
from avonitor_core.domains.telemetry.service import TelemetryService

# Errores que se le explican a quien corre el comando, sin traza: datos que no existen,
# repetidos o inválidos.
EXPECTED_ERRORS = (
    DuplicateFarmError,
    FarmNotFoundError,
    InvalidNodeError,
    UserNotFoundError,
)


def build_parser() -> argparse.ArgumentParser:
    """Subcomandos del alta: crear finca, agregar lote, agregar nodo, asignar y listar."""
    parser = argparse.ArgumentParser(description="Alta de fincas, lotes y nodos de AvoNitor.")
    commands = parser.add_subparsers(dest="command", required=True)

    create = commands.add_parser("create", help="Crear una finca con sus reglas de alerta")
    create.add_argument("farm", help="Identificador MQTT de la finca (finca-uts)")
    create.add_argument("--name", required=True)
    create.add_argument("--municipality", required=True)
    create.add_argument("--latitude", required=True, type=Decimal)
    create.add_argument("--longitude", required=True, type=Decimal)

    plot = commands.add_parser("add-plot", help="Agregar un lote a una finca")
    plot.add_argument("farm")
    plot.add_argument("name", help="Nombre del lote («Lote norte»)")
    plot.add_argument("--area-ha", type=Decimal)
    plot.add_argument("--variety", help="Variedad sembrada (Hass); el modelo la usa")

    node = commands.add_parser("add-node", help="Registrar un nodo en un lote")
    node.add_argument("farm")
    node.add_argument("plot", help="Nombre del lote")
    node.add_argument("node", help="Identificador MQTT del nodo (nodo-lab-01)")
    node.add_argument("--name", required=True, help="Nombre en pantalla («Nodo 01»)")
    node.add_argument("--latitude", type=Decimal)
    node.add_argument("--longitude", type=Decimal)

    assign = commands.add_parser("assign", help="Dar a un usuario acceso a una finca")
    assign.add_argument("email")
    assign.add_argument("farm")

    commands.add_parser("list", help="Fincas con sus lotes y nodos")
    return parser


def new_farm(session: Session, data: FarmCreate) -> tuple[FarmRead, int]:
    """Crea la finca con sus reglas de alerta por defecto y devuelve cuántas reglas creó.
    Lanza `DuplicateFarmError` si el identificador ya existe."""
    farm = FarmService(session).create_farm(data)
    rules = AlertService(session).add_default_rules(farm.id)
    return farm, len(rules)


def new_plot(
    session: Session, mqtt_farm_id: str, data: PlotCreate, variety: str | None = None
) -> PlotRead:
    """Agrega el lote y, si se da, su cultivo (el modelo usa la variedad). Lanza
    `FarmNotFoundError` o `DuplicateFarmError` si el lote ya existe en la finca."""
    farms = FarmService(session)
    plot = farms.add_plot(mqtt_farm_id, data)
    if variety:
        farms.add_crop(plot.id, CropCreate(variety=variety))
    return plot


def new_node(
    session: Session,
    mqtt_farm_id: str,
    plot_name: str,
    mqtt_node_id: str,
    name: str,
    latitude: Decimal | None = None,
    longitude: Decimal | None = None,
) -> NodeRead:
    """Registra el nodo en el lote de la finca, buscado por nombre. Lanza `FarmNotFoundError`
    si falta la finca o el lote, e `InvalidNodeError` si el nodo ya existe."""
    farms = FarmService(session)
    farm = farms.get_farm(mqtt_farm_id)
    plot = farms.get_plot(mqtt_farm_id, plot_name)
    return DeviceService(session).register_node(
        NodeCreate(
            farm_id=farm.id,
            plot_id=plot.id,
            mqtt_node_id=mqtt_node_id,
            name=name,
            latitude=latitude,
            longitude=longitude,
        )
    )


def edit_node(
    session: Session,
    node: NodeRead,
    plot_name: str | None = None,
    name: str | None = None,
    latitude: Decimal | None = None,
    longitude: Decimal | None = None,
) -> tuple[NodeRead, str]:
    """Cambia el nombre, el lote (buscado por nombre en la finca del nodo) o la ubicación de
    un nodo; lo que llegue en `None` queda igual. Devuelve el nodo y el nombre de su lote.
    Lanza `FarmNotFoundError` si la finca no tiene ese lote y `ValidationError` si llega una
    sola coordenada."""
    farms = FarmService(session)
    farm = next(item for item in farms.list_farms() if item.id == node.farm_id)
    plot_id = farms.get_plot(farm.mqtt_farm_id, plot_name).id if plot_name else None
    updated = DeviceService(session).update_node(
        node.id, NodeUpdate(plot_id=plot_id, name=name, latitude=latitude, longitude=longitude)
    )
    lots = {plot.id: plot.name for plot in farms.list_plots(farm.mqtt_farm_id)}
    return updated, lots[updated.plot_id]


class PlotInUseError(ValueError):
    """El lote todavía tiene nodos: borrarlo los dejaría sin lote."""


def edit_plot(
    session: Session,
    mqtt_farm_id: str,
    name: str,
    data: PlotUpdate,
    now: datetime,
    variety: str | None = None,
) -> tuple[PlotRead, str | None]:
    """Cambia el nombre o el área del lote y, si llega una variedad distinta de la actual, la
    registra como cultivo nuevo sembrado el día de `now` en la finca (resiembra: el anterior
    queda en el historial). Con la fecha, el cultivo nuevo es el vigente aunque el anterior no
    la tenga. Devuelve el lote y su variedad. Lanza `FarmNotFoundError` o
    `DuplicateFarmError`."""
    farms = FarmService(session)
    plot = farms.update_plot(mqtt_farm_id, name, data)
    if variety and variety != farms.plot_variety(plot.id):
        planted_at = now.astimezone(FARM_TIMEZONE).date()
        farms.add_crop(plot.id, CropCreate(variety=variety, planted_at=planted_at))
    return plot, farms.plot_variety(plot.id)


def remove_plot(session: Session, mqtt_farm_id: str, name: str) -> None:
    """Borra un lote sin nodos (ni activos ni retirados) ni lecturas de pH: un nodo retirado y
    una lectura vieja conservan su lote para que el historial siga diciendo dónde se midió.
    Lanza `FarmNotFoundError` o `PlotInUseError`."""
    plot = FarmService(session).get_plot(mqtt_farm_id, name)
    in_plot = [
        node.mqtt_node_id
        for node in DeviceService(session).list_nodes(mqtt_farm_id)
        if node.plot_id == plot.id
    ]
    if in_plot:
        raise PlotInUseError(
            f"El lote {name!r} tiene los nodos {', '.join(in_plot)}: muévalos a otro lote antes"
        )
    if TelemetryService(session).manual_readings_in_plot(plot.id):
        raise PlotInUseError(f"El lote {name!r} tiene lecturas de pH: su historial lo cita")
    FarmService(session).delete_plot(mqtt_farm_id, name)


def create_farm(session: Session, args: argparse.Namespace) -> str:
    """Crea la finca y sus reglas de alerta por defecto."""
    farm, rules = new_farm(
        session,
        FarmCreate(
            mqtt_farm_id=args.farm,
            name=args.name,
            municipality=args.municipality,
            latitude=args.latitude,
            longitude=args.longitude,
        ),
    )
    return f"Finca creada: {farm.mqtt_farm_id} ({farm.name}), {rules} reglas de alerta"


def add_plot(session: Session, args: argparse.Namespace) -> str:
    """Agrega el lote y, si se dio, su cultivo."""
    plot = new_plot(
        session, args.farm, PlotCreate(name=args.name, area_ha=args.area_ha), args.variety
    )
    variety = f", {args.variety}" if args.variety else ""
    return f"Lote creado: {plot.name} en {args.farm}{variety}"


def add_node(session: Session, args: argparse.Namespace) -> str:
    """Registra el nodo en el lote."""
    node = new_node(
        session, args.farm, args.plot, args.node, args.name, args.latitude, args.longitude
    )
    return f"Nodo registrado: {node.mqtt_node_id} ({node.name}) en {args.plot}"


def assign_farm(session: Session, args: argparse.Namespace) -> str:
    """Da al usuario acceso a la finca (un `admin` ya ve todas)."""
    auth = AuthService(session)
    user = auth.get_user_by_email(args.email)
    auth.assign_farm(user.id, args.farm)
    return f"{user.email} ya ve la finca {args.farm}"


def list_farms(session: Session, _args: argparse.Namespace) -> str:
    """Cada finca con sus lotes y los nodos de cada lote."""
    farms = FarmService(session)
    devices = DeviceService(session)
    lines = []
    for farm in farms.list_farms():
        lines.append(f"{farm.mqtt_farm_id}: {farm.name} · {farm.municipality}")
        nodes = devices.list_nodes(farm.mqtt_farm_id)
        for plot in farms.list_plots(farm.mqtt_farm_id):
            lines.append(f"  {plot.name}")
            lines.extend(
                f"    {node.mqtt_node_id} ({node.name})"
                for node in nodes
                if node.plot_id == plot.id
            )
    return "\n".join(lines) or "No hay fincas."


ACTIONS = {
    "create": create_farm,
    "add-plot": add_plot,
    "add-node": add_node,
    "assign": assign_farm,
    "list": list_farms,
}


def main(argv: list[str] | None = None) -> int:
    """Corre el subcomando y devuelve el código de salida (0 si salió bien)."""
    args = build_parser().parse_args(argv)
    try:
        with SessionLocal() as session:
            print(ACTIONS[args.command](session, args))
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in e['loc']) or 'datos'}: {e['msg']}"
            for e in error.errors(include_input=False)
        )
        print(f"Datos inválidos: {problems}", file=sys.stderr)
        return 1
    except EXPECTED_ERRORS as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def run() -> None:
    sys.exit(main())
