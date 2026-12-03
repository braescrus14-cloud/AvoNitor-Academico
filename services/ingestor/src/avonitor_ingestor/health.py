"""Salud del ingestor para el `HEALTHCHECK` de la imagen.

El ingestor no expone HTTP, así que mientras está conectado al broker escribe un latido en un
archivo cada `BEAT_EVERY_S` (`beat`). El `HEALTHCHECK` corre este módulo: sale con 0 si el
último latido es reciente y con 1 si no. Sin broker no hay latido: las tareas se cancelan al
perder la conexión (`main.py`) y Docker marca el contenedor como `unhealthy`.

    python -m avonitor_ingestor.health
"""

import asyncio
import sys
import time
from pathlib import Path

# En /tmp porque es lo único escribible con cualquier uid (estándar de los servidores del CIAI).
BEAT_FILE = Path("/tmp/avonitor-ingestor.alive")
BEAT_EVERY_S = 10.0
# Tres latidos perdidos: aguanta una pausa corta sin dar falsas alarmas.
MAX_AGE_S = 3 * BEAT_EVERY_S


async def beat(path: Path = BEAT_FILE, every_s: float = BEAT_EVERY_S) -> None:
    """Toca `path` cada `every_s` segundos, para siempre (corre junto a las demás tareas)."""
    while True:
        path.touch()
        await asyncio.sleep(every_s)


def is_alive(
    path: Path = BEAT_FILE, max_age_s: float = MAX_AGE_S, now: float | None = None
) -> bool:
    """True si `path` existe y su último latido tiene menos de `max_age_s` segundos."""
    try:
        age_s = (time.time() if now is None else now) - path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age_s < max_age_s


if __name__ == "__main__":
    sys.exit(0 if is_alive() else 1)
