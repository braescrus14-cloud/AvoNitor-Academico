"""Publica en el broker las lecturas de un ESP32 real conectado por USB, como si fuera un nodo.

La placa corre el firmware en modo recolección (`firmware/sensor-node`, entorno `collector`),
que imprime por el puerto serie una línea por lectura:

    R,seq,uptime_ms,soil_adc_raw,soil_moisture_pct,air_temperature_c,air_humidity_pct,light_detected

El puente convierte cada línea en `telemetry.v2` y publica el estado `node-status.v1` con Last
Will, igual que el nodo con Wi-Fi. Así se prueban el ingestor, el core y el modelo con
lecturas reales sin flashear la placa ni escribir el Wi-Fi en ella.

No acciona el relé: el firmware de recolección no recibe órdenes. Las órdenes de riego que
mande el core no tienen ack y vencen en el core, como con un nodo que no responde. Ejemplo:

    uv run --package avonitor-node-simulator avonitor-node-bridge \\
        --port COM3 --farm finca-prueba --node nodo-casa-01
"""

import argparse
import asyncio
import json
import logging
import math
import os
import sys
from dataclasses import dataclass
from datetime import UTC, datetime

import aiomqtt
import serial

from avonitor_simulator.main import LAST_WILL, topic
from avonitor_simulator.node import iso_utc

log = logging.getLogger("avonitor.bridge")

# El firmware de recolección escribe a esta velocidad (`platformio.ini`, `monitor_speed`).
DEFAULT_BAUD = 115200
# Sin línea en este tiempo, `readline` devuelve vacío y se vuelve a intentar.
READ_TIMEOUT_S = 2.0
COLUMNS = (
    "seq",
    "uptime_ms",
    "soil_adc_raw",
    "soil_moisture_pct",
    "air_temperature_c",
    "air_humidity_pct",
    "light_detected",
)
# Rangos de `telemetry.v2`: un valor fuera de ellos (p. ej. el DHT22 sin respuesta) no se envía.
RANGES = {
    "soil_adc_raw": (0, 4095),
    "soil_moisture_pct": (0, 100),
    "air_temperature_c": (-20, 60),
    "air_humidity_pct": (0, 100),
}
FIRMWARE_VERSION = "puente-serie-0.1.0"


@dataclass(frozen=True)
class CollectorLine:
    """Una lectura del recolector, con `None` en lo que el sensor no pudo leer."""

    seq: int
    uptime_ms: int
    readings: dict


def number(text: str) -> float | None:
    """`"28.5"` → 28.5; `"nan"`, `""` o algo ilegible → `None`."""
    try:
        value = float(text)
    except ValueError:
        return None
    return None if math.isnan(value) or math.isinf(value) else value


def parse_line(line: str) -> CollectorLine | None:
    """Lectura de una línea `R,...` del recolector; `None` si es un comentario o está rota."""
    parts = line.strip().split(",")
    if parts[0] != "R" or len(parts) != len(COLUMNS) + 1:
        return None
    raw = dict(zip(COLUMNS, parts[1:], strict=True))
    seq, uptime_ms = number(raw["seq"]), number(raw["uptime_ms"])
    if seq is None or uptime_ms is None or seq < 0:
        return None
    readings: dict = {}
    for key, (low, high) in RANGES.items():
        value = number(raw[key])
        if value is not None and low <= value <= high:
            readings[key] = int(value) if key == "soil_adc_raw" else round(value, 1)
    light = number(raw["light_detected"])
    if light in (0, 1):
        readings["light_detected"] = light == 1
    return CollectorLine(int(seq), int(uptime_ms), readings)


def telemetry(node_id: str, line: CollectorLine, now: datetime) -> dict:
    """Mensaje `telemetry.v2` de esa lectura, con la hora en que llegó por el puerto."""
    return {
        "schema": "telemetry.v2",
        "node_id": node_id,
        "ts": iso_utc(now),
        "seq": line.seq,
        "readings": line.readings,
    }


def status(line: CollectorLine | None, now: datetime) -> dict:
    """`node-status.v1` en línea; el puente nunca tiene la válvula abierta."""
    return {
        "schema": "node-status.v1",
        "online": True,
        "firmware_version": FIRMWARE_VERSION,
        "uptime_s": 0 if line is None else line.uptime_ms // 1000,
        "valve_open": False,
        "ts": iso_utc(now),
    }


async def bridge(args: argparse.Namespace) -> None:
    """Lee el puerto y publica cada lectura hasta que se interrumpa."""
    status_topic = topic(args.farm, args.node, "status")
    will = aiomqtt.Will(status_topic, LAST_WILL, qos=1, retain=True)
    with serial.Serial(args.port, args.baud, timeout=READ_TIMEOUT_S) as port:
        async with aiomqtt.Client(
            args.host,
            args.port_mqtt,
            username=args.username or None,
            password=args.password or None,
            identifier=f"puente-{args.farm}-{args.node}",
            will=will,
        ) as client:
            payload = json.dumps(status(None, datetime.now(UTC)))
            await client.publish(status_topic, payload, qos=1, retain=True)
            log.info("Leyendo %s y publicando como %s/%s", args.port, args.farm, args.node)
            while True:
                text = await asyncio.to_thread(port.readline)
                line = parse_line(text.decode("utf-8", errors="replace"))
                if line is None:
                    continue
                now = datetime.now(UTC)
                message = telemetry(args.node, line, now)
                await client.publish(
                    topic(args.farm, args.node, "telemetry"), json.dumps(message), qos=1
                )
                if line.seq % args.status_every == 0:
                    payload = json.dumps(status(line, now))
                    await client.publish(status_topic, payload, qos=1, retain=True)
                log.info("%s seq=%s %s", args.node, line.seq, message["readings"])


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", required=True, help="Puerto serie de la placa (COM3)")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    parser.add_argument("--farm", required=True, help="`{farm}` del tópico, registrado en la base")
    parser.add_argument("--node", required=True, help="`{node}` del tópico, registrado en la base")
    parser.add_argument(
        "--status-every", type=int, default=12, help="Cada cuántas lecturas reenvía el estado"
    )
    parser.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    parser.add_argument("--port-mqtt", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    parser.add_argument("--username", default=os.environ.get("MQTT_USERNAME", ""))
    parser.add_argument("--password", default=os.environ.get("MQTT_PASSWORD", ""))
    return parser.parse_args(argv)


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    # aiomqtt no funciona con el bucle Proactor que Python usa por defecto en Windows.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(bridge(parse_args()), loop_factory=loop_factory)


if __name__ == "__main__":
    run()
