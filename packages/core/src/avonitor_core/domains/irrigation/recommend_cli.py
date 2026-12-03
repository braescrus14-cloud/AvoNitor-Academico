"""Comando para recomendar el riego de todos los nodos activos, pensado para correr cada 30 min:

    uv run --package avonitor-core avonitor-recommend

Cada recomendación queda con `trigger=automatic` (`datos-api.md`: análisis programado cada
`schedule_minutes`). Cómo programarlo (cron o el servicio `irrigation-recommend` de Compose)
está en `infra/README.md`. Los nodos en modo automático que lo necesitan quedan con su orden
de riego `pending` (`IrrigationService.irrigate_if_due`), y el ingestor la envía.

En los servidores corren dos copias de este comando. Corre una sola vez por franja de
`RECOMMEND_EVERY` (`avonitor_core.scheduling`): si la otra copia ya recomendó en esa franja,
sale con 0 sin hacer nada. Por eso se puede llamar más seguido que cada 30 min (Compose lo
llama cada 5 min): si una copia se cae, la otra toma la siguiente franja.

Sale con 1 si algún nodo falló, para que cron o Compose lo dejen en el log; los demás se
recomiendan igual. Una inferencia caída no es un fallo: se guarda la recomendación sin modelo.
"""

import argparse
import logging
import sys
from datetime import UTC, datetime, timedelta

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal, engine
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.scheduling import exclusive, slot_start

logger = logging.getLogger(__name__)

# Cada cuánto se analiza cada nodo (`datos-api.md`, `schedule_minutes` del análisis programado).
RECOMMEND_EVERY = timedelta(minutes=30)


def main(argv: list[str] | None = None) -> int:
    """Recomienda para todos los nodos activos y devuelve el código de salida (0 si no falló
    ninguno)."""
    parser = argparse.ArgumentParser(description="Recomienda el riego de los nodos activos.")
    parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    now = datetime.now(UTC)
    since = slot_start(now, RECOMMEND_EVERY)
    with exclusive(engine, "irrigation-recommend") as taken, SessionLocal() as session:
        service = IrrigationService(session)
        if not taken or service.scheduled_run_done(since):
            logger.info("La franja de las %s ya tiene análisis: no se repite", since)
            return 0
        batch = service.recommend_active_nodes(now)
    irrigate = sum(r.irrigation_recommended for r in batch.recommendations)
    logger.info(
        "Recomendación para %d nodos (%d con riego, %d regando solos); fallaron %d",
        len(batch.recommendations),
        irrigate,
        len(batch.commands),
        len(batch.failed),
    )
    return 1 if batch.failed else 0


def run() -> None:
    sys.exit(main())
