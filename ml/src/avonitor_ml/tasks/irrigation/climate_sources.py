"""Clima real de Santander para el simulador: Open-Meteo (ERA5), NASA POWER y el ONI de NOAA.

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.climate_sources`

- **Archivo histórico de Open-Meteo** (ERA5 de Copernicus, CC BY 4.0): clima horario de cada
  municipio desde 2015. Es el mismo proveedor que usa el sistema en producción, con el mismo
  sesgo: en el piedemonte del Macizo de Santander su lluvia es varias veces la real
  (`docs/ml/simulacion.md`, sección 3).
- **NASA POWER** (`PRECTOTCORR`, MERRA-2 corregido con los pluviómetros de GPCP, dominio público):
  lluvia mensual de referencia para corregir ese sesgo. Es gruesa (0,5°), así que solo se usan
  sus totales mensuales, no su secuencia.
- **ONI de NOAA CPC** (dominio público): fase de El Niño o La Niña de cada mes.

Los archivos se guardan en `ml/data/external/climate/` (fuera de git) con un `manifest.json` que
dice de dónde salieron y cuándo.
"""

import argparse
import json
import logging
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.paths import DATA_DIR

logger = logging.getLogger(__name__)

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
POWER_URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"
POWER_ANNUAL_KEY = "13"  # NASA POWER agrega el promedio anual como mes 13
ONI_URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
CLIMATE_DIR = DATA_DIR / "external" / "climate"
TIMEZONE = "America/Bogota"  # UTC-5 sin horario de verano: la hora local es la del nodo
ARCHIVE_VARIABLES = (
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "shortwave_radiation",
    "wind_speed_10m",
    "cloud_cover",
)
REQUEST_TIMEOUT_S = 600  # 11 años horarios de una celda tardan unos 2-3 min en llegar
RETRIES = 4
RETRY_WAIT_S = 10
# El ONI es una media móvil de tres meses: se asigna al mes del centro (DJF → enero).
ONI_SEASON_MONTH = {
    "DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
    "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12,
}  # fmt: skip


def _download(url: str, params: dict[str, Any] | None = None) -> bytes:
    """Descarga `url` con reintentos; lanza `RuntimeError` si nunca responde."""
    full_url = f"{url}?{urllib.parse.urlencode(params)}" if params else url
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(full_url, timeout=REQUEST_TIMEOUT_S) as response:
                return response.read()
        except OSError as error:
            logger.warning("Intento %d de %d falló para %s: %s", attempt, RETRIES, url, error)
            time.sleep(RETRY_WAIT_S * attempt)
    raise RuntimeError(f"No se pudo descargar {url} tras {RETRIES} intentos")


def _hourly_frame(payload: bytes, variables: tuple[str, ...]) -> tuple[pd.DataFrame, float]:
    """Convierte la respuesta de Open-Meteo en un DataFrame horario y su elevación de celda."""
    data = json.loads(payload)
    hourly = data.get("hourly")
    if not hourly or "time" not in hourly:
        raise ValueError(f"Respuesta de Open-Meteo sin datos horarios: {data.get('reason', data)}")
    missing = [name for name in variables if name not in hourly]
    if missing:
        raise ValueError(f"Open-Meteo no devolvió {missing}")
    frame = pd.DataFrame({name: hourly[name] for name in variables})
    frame.insert(0, "time", pd.to_datetime(hourly["time"]))
    return frame, float(data["elevation"])


def fetch_location(location: dict[str, Any], spec: dict[str, Any]) -> pd.DataFrame:
    """Clima horario real de un municipio según el archivo de Open-Meteo."""
    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "timezone": TIMEZONE,
        "wind_speed_unit": "ms",
        "start_date": spec["start_date"],
        "end_date": spec["end_date"],
        "hourly": ",".join(ARCHIVE_VARIABLES),
    }
    frame, elevation = _hourly_frame(_download(ARCHIVE_URL, params), ARCHIVE_VARIABLES)
    frame["grid_elevation_m"] = elevation
    return frame


def parse_power_monthly(payload: bytes) -> pd.DataFrame:
    """Lluvia mensual (mm) de NASA POWER; descarta el mes 13 (anual) y los vacíos (-999)."""
    data = json.loads(payload)
    try:
        values = data["properties"]["parameter"]["PRECTOTCORR"]
    except KeyError as error:
        raise ValueError(
            f"Respuesta de NASA POWER sin PRECTOTCORR: {data.get('messages')}"
        ) from error
    rows = []
    for key, mm_per_day in values.items():
        year, month = int(key[:4]), key[4:]
        if month == POWER_ANNUAL_KEY or mm_per_day < 0:
            continue
        days = pd.Period(year=year, month=int(month), freq="M").days_in_month
        rows.append({"year": year, "month": int(month), "rain_mm": mm_per_day * days})
    if not rows:
        raise ValueError("NASA POWER no devolvió meses válidos")
    return pd.DataFrame(rows)


def fetch_power(location: dict[str, Any], spec: dict[str, Any]) -> pd.DataFrame:
    """Lluvia mensual de referencia de NASA POWER para un municipio."""
    params = {
        "parameters": "PRECTOTCORR",
        "community": "AG",
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "start": spec["power_years"][0],
        "end": spec["power_years"][1],
        "format": "JSON",
    }
    return parse_power_monthly(_download(POWER_URL, params))


def parse_oni(text: str) -> pd.DataFrame:
    """Lee la tabla del ONI (`SEAS YR TOTAL ANOM`) y devuelve año, mes y anomalía."""
    rows = []
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) == 4 and parts[0] in ONI_SEASON_MONTH:
            rows.append(
                {"year": int(parts[1]), "month": ONI_SEASON_MONTH[parts[0]], "oni": float(parts[3])}
            )
    if not rows:
        raise ValueError("El texto del ONI no tiene filas válidas")
    return pd.DataFrame(rows)


def location_path(name: str, output_dir: Path = CLIMATE_DIR) -> Path:
    """Ruta del archivo de clima de un municipio."""
    return output_dir / f"open-meteo-{name}.csv.gz"


def power_path(name: str, output_dir: Path = CLIMATE_DIR) -> Path:
    """Ruta de la lluvia mensual de referencia de un municipio."""
    return output_dir / f"nasa-power-{name}.csv"


def oni_path(output_dir: Path = CLIMATE_DIR) -> Path:
    """Ruta del archivo del ONI."""
    return output_dir / "noaa-oni.csv"


def _download_location(
    location: dict[str, Any], spec: dict[str, Any], output_dir: Path, force: bool
) -> tuple[str, dict[str, Any]]:
    """Descarga un municipio si no está guardado (o si `force`) y devuelve su entrada."""
    path = location_path(location["name"], output_dir)
    if force or not path.exists():
        fetch_location(location, spec).to_csv(path, index=False)
    reference = power_path(location["name"], output_dir)
    if force or not reference.exists():
        fetch_power(location, spec).to_csv(reference, index=False)
    rows = len(pd.read_csv(path, usecols=["time"]))
    logger.info("%s: %d horas", location["name"], rows)
    return location["name"], {"rows": rows, "file": path.name}


def download_all(
    config: dict[str, Any], output_dir: Path = CLIMATE_DIR, workers: int = 1, force: bool = False
) -> dict[str, Any]:
    """Descarga el clima de todos los municipios y el ONI; devuelve el manifiesto.

    Los municipios ya guardados no se vuelven a pedir salvo con `force`.
    """
    spec = config["real_climate"]
    output_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        files = dict(
            pool.map(
                lambda location: _download_location(location, spec, output_dir, force),
                spec["locations"],
            )
        )
    oni = parse_oni(_download(ONI_URL).decode("utf-8"))
    oni.to_csv(oni_path(output_dir), index=False)
    manifest = {
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sources": {"archive": ARCHIVE_URL, "rain_reference": POWER_URL, "oni": ONI_URL},
        "licenses": {
            "open-meteo": "CC BY 4.0 (ERA5: Copernicus)",
            "nasa-power": "NASA, dominio público",
            "oni": "NOAA, dominio público",
        },
        "period": [spec["start_date"], spec["end_date"]],
        "files": files,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def main() -> None:
    """Descarga el clima real a `ml/data/external/climate/`."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output-dir", type=Path, default=CLIMATE_DIR)
    parser.add_argument("--workers", type=int, default=3, help="descargas simultáneas")
    parser.add_argument("--force", action="store_true", help="volver a descargar todo")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    download_all(
        load_task_config("irrigation_simulation"), args.output_dir, args.workers, args.force
    )


if __name__ == "__main__":
    main()
