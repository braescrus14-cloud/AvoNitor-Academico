"""Tareas programadas que corren una sola vez aunque haya dos copias del sistema.

En los servidores del CIAI todo corre en dos copias (`docs/despliegue/README.md`), y cada copia
lanza las mismas tareas programadas (`avonitor-recommend`, `avonitor-refresh-weather`). Sin
coordinarlas, cada análisis se haría dos veces y podría pedir dos riegos automáticos casi al
mismo tiempo.

Cada tarea corre por **franjas** fijas (`slot_start`): la recomendación, una por cada media hora
del reloj, y el clima, una por hora. La primera copia que llega a una franja la corre y la otra
la salta, porque ve en la base lo que ya hizo la primera. `exclusive` evita que las dos lleguen
al mismo tiempo: mientras una corre, la otra espera a la siguiente vuelta.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


def slot_start(now: datetime, every: timedelta) -> datetime:
    """Inicio de la franja de `every` en la que cae `now`, contando desde la medianoche UTC.

    Con `every` de 30 min, las 10:47 caen en la franja de las 10:30.
    """
    moment = now.astimezone(UTC)
    midnight = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    slots = (moment - midnight) // every
    return midnight + slots * every


@contextmanager
def exclusive(engine: Engine, job: str) -> Iterator[bool]:
    """`True` si esta copia toma la tarea `job`; `False` si otra copia la está corriendo.

    En PostgreSQL usa un *advisory lock* con su propia conexión, para que no lo suelte el
    `commit` de la sesión de trabajo, y lo libera al salir. Si el proceso muere, PostgreSQL lo
    suelta al cerrarse la conexión. En SQLite (pruebas y desarrollo) siempre devuelve `True`:
    ahí corre una sola copia.
    """
    if engine.dialect.name != "postgresql":
        yield True
        return
    with engine.connect() as connection:
        key = {"job": job}
        taken = connection.scalar(text("SELECT pg_try_advisory_lock(hashtext(:job))"), key)
        connection.commit()
        if not taken:
            logger.info("La tarea %s ya está corriendo en otra copia; esta la salta", job)
        try:
            yield bool(taken)
        finally:
            if taken:
                connection.scalar(text("SELECT pg_advisory_unlock(hashtext(:job))"), key)
                connection.commit()
