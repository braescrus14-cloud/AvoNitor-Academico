"""Comando para refrescar el clima de todas las fincas, pensado para correr cada hora:

    uv run --package avonitor-core avonitor-refresh-weather

`GET /weather/today` solo consulta a Open-Meteo cuando alguien lo pide; sin este comando,
una finca que nadie mira se queda sin clima guardado. Cómo programarlo (cron o el servicio
`weather-refresh` de Compose) está en `infra/README.md`.

En los servidores corren dos copias de este comando. Corre una sola vez por hora del reloj
(`avonitor_core.scheduling`): la finca que la otra copia ya refrescó en esa hora se salta. Se
puede llamar más seguido que cada hora (Compose lo llama cada 5 min).

Después borra los pronósticos más viejos que `WEATHER_FORECAST_RETENTION_DAYS` (P-30,
[PROVISIONAL]); las observaciones se conservan.

Sale con 1 si el proveedor falló en alguna finca, para que cron o Compose lo dejen en el log;
las demás fincas se refrescan igual.
"""

import argparse
import logging
import sys
from datetime import UTC, datetime

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.config import settings
from avonitor_core.db import SessionLocal, engine
from avonitor_core.domains.weather.service import REFRESH_AFTER, WeatherService
from avonitor_core.scheduling import exclusive, slot_start

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Refresca el clima de todas las fincas y devuelve el código de salida (0 si no falló
    ninguna)."""
    parser = argparse.ArgumentParser(description="Refresca el clima de todas las fincas.")
    parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(UTC)
    with exclusive(engine, "weather-refresh") as taken, SessionLocal() as session:
        if not taken:
            return 0
        service = WeatherService(session)
        summary = service.refresh_all(now, since=slot_start(now, REFRESH_AFTER))
        purged = service.purge_old_forecasts(now, settings.weather_forecast_retention_days)
    logger.info(
        "Pronósticos de más de %d días borrados: %d",
        settings.weather_forecast_retention_days,
        purged,
    )
    logger.info(
        "Clima refrescado en %d fincas; fallaron %d: %s",
        len(summary.refreshed),
        len(summary.failed),
        ", ".join(summary.failed) or "ninguna",
    )
    return 1 if summary.failed else 0


def run() -> None:
    sys.exit(main())
