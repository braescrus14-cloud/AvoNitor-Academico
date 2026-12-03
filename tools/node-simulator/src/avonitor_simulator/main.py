"""Publica la telemetría y el estado de varios nodos simulados en el broker MQTT.

Cada nodo usa su propia conexión con Last Will en `status`, como el nodo real. Ejemplo:

    uv run --package avonitor-node-simulator avonitor-node-simulator \\
        --nodes nodo-01,nodo-02 --interval-s 5 --loss-pct 2 --disconnect nodo-02:90
"""

import argparse
import asyncio
import json
import logging
import os
import random
import sys
from datetime import UTC, datetime

import aiomqtt

from avonitor_simulator.node import SimulatedNode

log = logging.getLogger("avonitor.simulator")

TOPIC_PREFIX = "avonitor/v1"
# El firmware lee cada 60 s; el simulador va más rápido para ver cambios en la demostración.
DEFAULT_INTERVAL_S = 5.0
# El FDC acepta hasta 5 % de pérdida; por defecto se simula menos para ver el caso normal.
DEFAULT_LOSS_PCT = 2.0
LAST_WILL = json.dumps({"schema": "node-status.v1", "online": False})
# Cada cuánto revisa si un riego cumplió su duración (el firmware lo revisa en cada vuelta).
VALVE_CHECK_S = 1.0


def topic(farm_id: str, node_id: str, channel: str) -> str:
    return f"{TOPIC_PREFIX}/{farm_id}/{node_id}/{channel}"


def parse_disconnects(values: list[str]) -> dict[str, float]:
    """`["nodo-02:90"]` → `{"nodo-02": 90.0}`: el nodo se desconecta a los 90 s."""
    disconnects = {}
    for value in values:
        node_id, _, seconds = value.partition(":")
        if not seconds:
            raise argparse.ArgumentTypeError(f"Use nodo:segundos, no {value!r}")
        disconnects[node_id] = float(seconds)
    return disconnects


async def publish_status(client: aiomqtt.Client, node: SimulatedNode, farm: str) -> None:
    payload = json.dumps(node.status(datetime.now(UTC)))
    await client.publish(topic(farm, node.node_id, "status"), payload, qos=1, retain=True)


async def publish_acks(client: aiomqtt.Client, node: SimulatedNode, farm: str, acks) -> None:
    """Publica los acks y, si cambió la válvula, el estado con `valve_open`."""
    for ack in acks:
        await client.publish(
            topic(farm, node.node_id, "cmd/irrigation/ack"), json.dumps(ack), qos=1
        )
        log.info("%s %s %s %s", node.node_id, ack["action"], ack["status"], ack.get("detail", ""))
    if acks:
        await publish_status(client, node, farm)


async def answer_commands(client: aiomqtt.Client, node: SimulatedNode, farm: str) -> None:
    """Responde las órdenes de riego como el firmware: acks y estado de la válvula."""
    async for message in client.messages:
        try:
            order = json.loads(message.payload)
        except (TypeError, ValueError):
            log.warning("%s ignoró una orden que no es JSON", node.node_id)
            continue
        if isinstance(order, dict):
            await publish_acks(client, node, farm, node.handle_command(order, datetime.now(UTC)))


async def watch_valve(client: aiomqtt.Client, node: SimulatedNode, farm: str) -> None:
    """Corta el riego al cumplir su duración, aunque no llegue un `stop`."""
    while True:
        await publish_acks(client, node, farm, node.check_valve(datetime.now(UTC)))
        await asyncio.sleep(VALVE_CHECK_S)


async def publish_readings(
    client: aiomqtt.Client,
    node: SimulatedNode,
    args: argparse.Namespace,
    stop_after_s: float | None,
) -> None:
    """Publica las lecturas hasta `--count` o la desconexión simulada."""
    status_topic = topic(args.farm, node.node_id, "status")
    sent = 0
    while args.count is None or sent < args.count:
        now = datetime.now(UTC)
        if stop_after_s is not None and (now - node.started_at).total_seconds() >= stop_after_s:
            # Igual a lo que publicaría el broker con el Last Will al caerse el nodo.
            await client.publish(status_topic, LAST_WILL, qos=1, retain=True)
            log.info("%s desconectado", node.node_id)
            return
        message = node.next_reading(now, args.loss_pct)
        if message is None:
            log.info("%s perdió el mensaje seq=%s", node.node_id, node.lost[-1])
        else:
            payload = json.dumps(message)
            await client.publish(topic(args.farm, node.node_id, "telemetry"), payload, qos=1)
            log.info("%s seq=%s", node.node_id, message["seq"])
        sent += 1
        await asyncio.sleep(args.interval_s)


async def run_node(node: SimulatedNode, args: argparse.Namespace, stop_after_s: float | None):
    """Conecta un nodo, publica su estado y sus lecturas y responde sus órdenes de riego."""
    status_topic = topic(args.farm, node.node_id, "status")
    will = aiomqtt.Will(status_topic, LAST_WILL, qos=1, retain=True)
    async with aiomqtt.Client(
        args.host,
        args.port,
        username=args.username or None,
        password=args.password or None,
        identifier=f"simulador-{args.farm}-{node.node_id}",
        will=will,
    ) as client:
        node.started_at = datetime.now(UTC)
        await client.subscribe(topic(args.farm, node.node_id, "cmd/irrigation"), qos=1)
        await publish_status(client, node, args.farm)
        async with asyncio.TaskGroup() as tasks:
            commands = tasks.create_task(answer_commands(client, node, args.farm))
            valve = tasks.create_task(watch_valve(client, node, args.farm))
            await publish_readings(client, node, args, stop_after_s)
            commands.cancel()
            valve.cancel()


async def main(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    disconnects = parse_disconnects(args.disconnect)
    nodes = [
        SimulatedNode(node_id, random.Random(rng.random()), soil_moisture_pct=rng.uniform(35, 60))
        for node_id in args.nodes.split(",")
    ]
    await asyncio.gather(*(run_node(n, args, disconnects.get(n.node_id)) for n in nodes))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--farm", default="finca-uts")
    parser.add_argument("--nodes", default="nodo-01", help="Ids separados por coma")
    parser.add_argument("--interval-s", type=float, default=DEFAULT_INTERVAL_S)
    parser.add_argument("--loss-pct", type=float, default=DEFAULT_LOSS_PCT)
    parser.add_argument("--disconnect", action="append", default=[], help="nodo:segundos")
    parser.add_argument("--count", type=int, default=None, help="Lecturas por nodo y salir")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    parser.add_argument("--username", default=os.environ.get("MQTT_USERNAME", ""))
    parser.add_argument("--password", default=os.environ.get("MQTT_PASSWORD", ""))
    return parser.parse_args(argv)


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    # aiomqtt no funciona con el bucle Proactor que Python usa por defecto en Windows.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(main(parse_args()), loop_factory=loop_factory)


if __name__ == "__main__":
    run()
