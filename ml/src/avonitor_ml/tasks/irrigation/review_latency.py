"""Mide cuánto tarda la inferencia con la serie de un nodo, como la corrida de cada 30 min.

Uso, con `services/inference` corriendo y un modelo cargado:
`uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_latency --url http://127.0.0.1:8001`

Arma una serie de 721 h (la que manda el core, `inputs.HISTORY_HOURS` + 1) con una finca simulada
de clima sintético, la manda `--repeats` veces a `/v1/irrigation/predict` y las últimas 72 h a
`/v1/reading-quality/check` (`quality.QUALITY_WINDOW_H`), en serie, como `recommend_nodes`. Luego
repite con varios clientes a la vez para ver si el servicio aprovecha el paralelismo.
Solo usa la biblioteca estándar para el cliente HTTP; no importa `services/`.
"""

import argparse
import copy
import json
import logging
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.simulation.features import hourly_inputs
from avonitor_ml.tasks.irrigation.simulation.scenario import run_simulation

logger = logging.getLogger(__name__)

SERIES_HOURS = 721  # `inputs.HISTORY_HOURS` (720) más la hora de decisión
QUALITY_HOURS = 72  # `quality.QUALITY_WINDOW_H`
SIMULATED_DAYS = 40  # más que 721 h y la semana de calentamiento
COLOMBIA_UTC_OFFSET = timedelta(hours=5)  # America/Bogota es UTC−5, sin horario de verano
MILLISECONDS = 1000.0
REQUEST_TIMEOUT_S = 30
DECIMALS = 1


def _value(number: float) -> float | None:
    return None if np.isnan(number) else round(float(number), DECIMALS)


def node_series(seed: int) -> list[dict[str, Any]]:
    """Las últimas 721 h de una finca simulada, con el formato de `IrrigationHour`."""
    sim_config = copy.deepcopy(load_task_config("irrigation_simulation"))
    sim_config |= {"climate_source": "synthetic", "days": SIMULATED_DAYS}
    simulation = run_simulation(sim_config, seed, sites_count=1)
    inputs = hourly_inputs(simulation)
    hours = []
    for h in range(inputs.timestamps.shape[1] - SERIES_HOURS, inputs.timestamps.shape[1]):
        local = pd.Timestamp(inputs.timestamps[0, h])
        soil = _value(inputs.soil_moisture_pct[0, h])
        hours.append(
            {
                "hour": (local + COLOMBIA_UTC_OFFSET).strftime("%Y-%m-%dT%H:00:00Z"),
                "soil_moisture_pct": soil,
                "soil_moisture_min_pct": soil,
                "soil_moisture_max_pct": soil,
                "air_temperature_c": _value(inputs.air_temperature_c[0, h]),
                "air_humidity_pct": _value(inputs.air_humidity_pct[0, h]),
                "light_detected": _value(inputs.light_detected[0, h]),
                "rain_mm": _value(inputs.rain_mm[0, h]),
                "et0_mm": _value(inputs.et0_mm[0, h]),
                "forecast_24h_mm": _value(inputs.forecast_24h_mm[0, h]),
                "precipitation_probability_pct": _value(inputs.precipitation_probability_pct[0, h]),
                "weather_missing": bool(inputs.weather_missing[0, h]),
                "irrigated": bool(inputs.irrigated[0, h]),
            }
        )
    return hours


def _post(url: str, body: bytes) -> float:
    """Milisegundos de un POST con JSON; lanza `urllib.error.HTTPError` si no es 2xx."""
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as response:
        response.read()
    return (time.perf_counter() - started) * MILLISECONDS


def _summary(times: list[float]) -> dict[str, float]:
    return {
        "p50_ms": round(float(np.median(times)), 1),
        "p95_ms": round(float(np.percentile(times, 95)), 1),
        "mean_ms": round(float(np.mean(times)), 1),
    }


def benchmark(base_url: str, repeats: int, clients: list[int], seed: int) -> dict[str, Any]:
    """Latencia en serie de los dos endpoints y rendimiento con varios clientes a la vez."""
    hours = node_series(seed)
    predict_body = json.dumps({"variety": "hass", "hours": hours}).encode()
    quality_body = json.dumps({"hours": hours[-QUALITY_HOURS:]}).encode()
    predict_url = f"{base_url}/v1/irrigation/predict"
    quality_url = f"{base_url}/v1/reading-quality/check"
    for _ in range(3):  # calentamiento: la primera llamada carga cachés de pandas y sklearn
        _post(predict_url, predict_body)
        _post(quality_url, quality_body)
    serial = {
        "predict": _summary([_post(predict_url, predict_body) for _ in range(repeats)]),
        "quality": _summary([_post(quality_url, quality_body) for _ in range(repeats)]),
    }
    concurrent = {}
    for count in clients:
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=count) as pool:
            list(pool.map(lambda _: _post(predict_url, predict_body), range(repeats)))
        elapsed = time.perf_counter() - started
        concurrent[str(count)] = {"requests_per_s": round(repeats / elapsed, 1)}
    return {
        "series_hours": len(hours),
        "predict_payload_bytes": len(predict_body),
        "quality_payload_bytes": len(quality_body),
        "repeats": repeats,
        "serial": serial,
        "concurrent_predict": concurrent,
    }


def main() -> None:
    """Corre la medición contra `--url` e imprime el resultado en JSON."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", required=True, help="Base de la inferencia, sin barra final")
    parser.add_argument("--repeats", type=int, default=200)
    parser.add_argument("--clients", type=int, nargs="+", default=[1, 2, 4, 8])
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = benchmark(args.url.rstrip("/"), args.repeats, args.clients, args.seed)
    logger.info(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
