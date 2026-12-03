"""Registra en el PC las lecturas de un nodo en modo recolección conectado por USB.

Uso (desde la raíz, con el nodo cargado con `pio run -e collector -t upload`):

    uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.serial_collector \\
        record --port COM3 --node-id nodo-lab-01 --place "Laboratorio" --variety hass

    uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.serial_collector \\
        note --node-id nodo-lab-01 "Riego a mano: 500 ml"

`record` corre hasta Ctrl+C y guarda cada lectura apenas llega (`node_readings.py`). `note` se
usa desde otra consola mientras `record` sigue: deja la nota con la hora en `events.csv`, y así
quien entrene sabe por qué subió la humedad.
"""

import argparse
import logging
from collections.abc import Callable, Iterable
from datetime import UTC, datetime

import serial

from avonitor_ml.tasks.irrigation.node_readings import (
    ReadingStore,
    Site,
    parse_header,
    parse_reading,
)

logger = logging.getLogger(__name__)

DEFAULT_BAUD = 115200
# Sin datos en este tiempo, readline vuelve vacío y el bucle sigue (permite Ctrl+C en Windows).
READ_TIMEOUT_S = 2.0


def utc_now() -> datetime:
    """Hora UTC del PC, la que se guarda con cada lectura."""
    return datetime.now(UTC)


def record_lines(
    lines: Iterable[str], store: ReadingStore, clock: Callable[[], datetime] = utc_now
) -> None:
    """Guarda las lecturas y cabeceras de `lines`. Las demás líneas (arranque del ESP32,
    basura del puerto) se ignoran: no son del formato y no deben entrar al dataset."""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        header = parse_header(line)
        if header:
            store.add_header(header, clock())
            continue
        reading = parse_reading(line)
        if reading is None:
            logger.debug("Línea ignorada: %r", line)
            continue
        store.add_reading(reading, clock())
        logger.info(
            "#%d suelo %s %% · aire %s °C %s %% · luz %d (guardadas: %d)",
            reading.seq,
            reading.soil_moisture_pct,
            reading.air_temperature_c,
            reading.air_humidity_pct,
            int(reading.light_detected),
            store.saved,
        )


def serial_lines(port: str, baud: int) -> Iterable[str]:
    """Líneas del puerto serie, decodificadas como UTF-8 (los bytes inválidos se reemplazan)."""
    with serial.Serial(port, baud, timeout=READ_TIMEOUT_S) as connection:
        logger.info("Leyendo %s a %d baudios. Ctrl+C para terminar.", port, baud)
        while True:
            yield connection.readline().decode("utf-8", errors="replace")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    record = commands.add_parser("record", help="Registrar las lecturas del puerto serie")
    record.add_argument("--port", required=True, help="Puerto del nodo, p. ej. COM3 o /dev/ttyUSB0")
    record.add_argument("--baud", type=int, default=DEFAULT_BAUD)
    record.add_argument("--node-id", required=True, help="Id del nodo; nombra la carpeta")
    record.add_argument("--place", help="Dónde está la sonda (maceta, lote, laboratorio)")
    record.add_argument("--latitude", type=float, help="Para unir el clima de Open-Meteo")
    record.add_argument("--longitude", type=float)
    record.add_argument("--variety", choices=("hass", "lorena", "criollo"))

    note = commands.add_parser("note", help="Anotar un evento (riego a mano, lluvia, sonda movida)")
    note.add_argument("--node-id", required=True)
    note.add_argument("text", help="La nota, entre comillas")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Punto de entrada de la línea de comandos."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    args = _parser().parse_args(argv)
    if args.command == "note":
        ReadingStore(Site(node_id=args.node_id)).add_event(args.text, utc_now())
        logger.info("Nota guardada para %s", args.node_id)
        return
    site = Site(args.node_id, args.place, args.latitude, args.longitude, args.variety)
    store = ReadingStore(site)
    try:
        record_lines(serial_lines(args.port, args.baud), store)
    except KeyboardInterrupt:
        logger.info("Fin. %d lecturas guardadas en %s", store.saved, store.folder)
    except serial.SerialException as error:
        raise SystemExit(f"No se pudo leer {args.port}: {error}") from error


if __name__ == "__main__":
    main()
