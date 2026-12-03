"""Lecturas reales de un nodo en modo recolección (env `collector` del firmware) para el dataset.

El nodo manda por USB una línea CSV por lectura y algunas líneas de cabecera con su
calibración (`firmware/sensor-node/src/collector/collector_format.h`):

    # avonitor-collector firmware=0.1.0 format=1 interval_s=60
    R,<seq>,<uptime_ms>,<soil_adc_raw>,<soil_moisture_pct>,<air_temperature_c>,<air_humidity_pct>,<light_detected>

Este módulo las interpreta y las guarda en `ml/data/raw/irrigation/node-readings/<node_id>/`
(fuera de git): un CSV por día UTC, un `events.csv` con las notas de quien recolecta (riegos a
mano, lluvia, si se movió la sonda) y un `manifest.json` con el lugar y la calibración. La hora
la pone el PC al recibir cada línea: sin red, el ESP32 no tiene reloj.
"""

import csv
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from avonitor_ml.common.paths import DATA_DIR

logger = logging.getLogger(__name__)

READINGS_DIR = DATA_DIR / "raw" / "irrigation" / "node-readings"
SUPPORTED_FORMAT = "1"
READING_PREFIX = "R"
HEADER_PREFIX = "#"
# Rangos de contracts/schemas/telemetry.v2.json: fuera de ellos el sensor falló y el valor se
# guarda vacío, igual que haría el sistema (RF-21).
RANGES = {
    "soil_adc_raw": (0, 4095),
    "soil_moisture_pct": (0.0, 100.0),
    "air_temperature_c": (-20.0, 60.0),
    "air_humidity_pct": (0.0, 100.0),
}
MEASURES = tuple(RANGES)
READING_COLUMNS = (
    "received_at",
    "node_id",
    "session",
    "seq",
    "uptime_ms",
    *MEASURES,
    "light_detected",
)
EVENT_COLUMNS = ("received_at", "node_id", "note")


@dataclass(frozen=True)
class Reading:
    """Una lectura del nodo. Un valor `None` es un sensor que falló o se salió de rango."""

    seq: int
    uptime_ms: int
    soil_adc_raw: int | None
    soil_moisture_pct: float | None
    air_temperature_c: float | None
    air_humidity_pct: float | None
    light_detected: bool


def parse_header(line: str) -> dict[str, str]:
    """Pares `clave=valor` de una línea de cabecera; `{}` si no es cabecera."""
    if not line.startswith(HEADER_PREFIX):
        return {}
    pairs = (token.split("=", 1) for token in line[1:].split() if "=" in token)
    return {key: value for key, value in pairs}


def parse_reading(line: str) -> Reading | None:
    """La lectura de una línea `R,...`, o `None` si la línea no es una lectura bien formada."""
    fields = line.strip().split(",")
    if len(fields) != len(READING_COLUMNS) - 2 or fields[0] != READING_PREFIX:
        return None
    try:
        seq, uptime_ms = int(fields[1]), int(fields[2])
        values = [_measure(name, raw) for name, raw in zip(MEASURES, fields[3:7], strict=True)]
        light = {"1": True, "0": False}[fields[7]]
    except (ValueError, KeyError):
        return None
    adc, soil, temperature, humidity = values
    return Reading(
        seq,
        uptime_ms,
        None if adc is None else int(adc),
        soil,
        temperature,
        humidity,
        light,
    )


def _measure(name: str, raw: str) -> float | None:
    if raw == "":
        return None
    value = float(raw)
    low, high = RANGES[name]
    if not low <= value <= high:
        logger.warning("%s fuera de rango (%s): se guarda vacío", name, raw)
        return None
    return value


@dataclass
class Site:
    """Dónde y con qué se recolecta. Lo necesita quien entrene para unir el clima y la variedad."""

    node_id: str
    place: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    variety: str | None = None
    sessions: list[dict[str, Any]] = field(default_factory=list)


class ReadingStore:
    """Guarda las lecturas, las notas y el manifiesto de un nodo. Escribe al instante (sin
    búfer), para no perder datos si se desconecta el cable o se cierra la consola."""

    def __init__(self, site: Site, root: Path | None = None) -> None:
        self.site = site
        self.folder = (root or READINGS_DIR) / site.node_id
        self.folder.mkdir(parents=True, exist_ok=True)
        self._merge_previous_manifest()
        # Cada corrida de `record` abre su propia sesión, aunque la carpeta ya tenga otras.
        self.session_open = False
        self.last_header: dict[str, str] = {}
        self.last_seq: int | None = None
        self.saved = 0

    def add_header(self, header: dict[str, str], now: datetime) -> None:
        """Anota la calibración del firmware en la sesión actual.

        Si cambia un valor ya anotado (se cargó otro firmware u otra calibración), las lecturas
        que siguen ya no son comparables con las anteriores: se abre otra sesión.
        """
        if header.get("format", SUPPORTED_FORMAT) != SUPPORTED_FORMAT:
            raise ValueError(f"Formato del firmware no soportado: {header['format']}")
        changed = any(self.last_header.get(key, value) != value for key, value in header.items())
        self.last_header |= header
        if not self.session_open or changed:
            self._start_session(now)
        self.site.sessions[-1]["firmware"].update(header)
        self._write_manifest()

    def add_reading(self, reading: Reading, now: datetime) -> None:
        """Guarda la lectura. Si `seq` volvió atrás, el nodo se reinició: empieza otra sesión."""
        restarted = self.last_seq is not None and reading.seq <= self.last_seq
        if not self.session_open or restarted:
            self._start_session(now)
        self.last_seq = reading.seq
        row = {
            "received_at": now.isoformat(timespec="seconds"),
            "node_id": self.site.node_id,
            "session": len(self.site.sessions),
            **asdict(reading),
            "light_detected": int(reading.light_detected),
        }
        self._append(self.folder / f"readings-{now.date().isoformat()}.csv", READING_COLUMNS, row)
        self.saved += 1

    def add_event(self, note: str, now: datetime) -> None:
        """Guarda una nota de quien recolecta, con la hora."""
        row = {
            "received_at": now.isoformat(timespec="seconds"),
            "node_id": self.site.node_id,
            "note": note,
        }
        self._append(self.folder / "events.csv", EVENT_COLUMNS, row)

    def _start_session(self, now: datetime) -> None:
        # Al reiniciarse, el nodo manda la cabecera ANTES de la lectura 0: la sesión nueva la
        # hereda para no quedar sin calibración.
        started_at = now.isoformat(timespec="seconds")
        self.site.sessions.append({"started_at": started_at, "firmware": dict(self.last_header)})
        self.session_open = True
        self.last_seq = None
        self._write_manifest()

    def _merge_previous_manifest(self) -> None:
        # Al volver a correr `record` sin --place o sin coordenadas, se conservan las anteriores:
        # el manifiesto describe la carpeta entera, no solo la última corrida.
        manifest = self.folder / "manifest.json"
        if not manifest.exists():
            return
        previous = json.loads(manifest.read_text(encoding="utf-8"))
        for name in ("place", "latitude", "longitude", "variety"):
            if getattr(self.site, name) is None:
                setattr(self.site, name, previous.get(name))
        self.site.sessions = previous.get("sessions", [])

    def _write_manifest(self) -> None:
        manifest = {"columns": list(READING_COLUMNS), **asdict(self.site)}
        (self.folder / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @staticmethod
    def _append(path: Path, columns: tuple[str, ...], row: dict[str, Any]) -> None:
        new_file = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            if new_file:
                writer.writeheader()
            writer.writerow(row)
