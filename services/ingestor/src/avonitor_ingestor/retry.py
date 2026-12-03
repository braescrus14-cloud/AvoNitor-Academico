"""Reintenta el guardado de un mensaje mientras la base no responde.

aiomqtt confirma el QoS 1 al broker apenas recibe el mensaje, antes de guardarlo: si la base
se cae y el mensaje se descarta, nadie lo vuelve a enviar. Por eso un fallo de conexión con
la base no descarta el mensaje: se reintenta el mismo hasta que la base vuelva.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

log = logging.getLogger("avonitor.ingestor")

# Espera antes del primer reintento; se duplica en cada fallo hasta el tope. Con 60 s de tope
# el ingestor vuelve a guardar a más tardar un minuto después de que la base se recupere.
RETRY_FIRST_WAIT_S = 1.0
RETRY_MAX_WAIT_S = 60.0


def is_transient(error: BaseException) -> bool:
    """Dice si el error es de conexión con la base (se reintenta) y no de los datos.

    `OperationalError` e `InterfaceError` son caídas de red, del pooler o de la base;
    `TimeoutError` es el pool sin conexiones libres. Cualquier otro error de la base
    (`DataError`, `IntegrityError`…) es del mensaje, salvo que SQLAlchemy marque la conexión
    como perdida (`connection_invalidated`).
    """
    if isinstance(error, OperationalError | InterfaceError | PoolTimeoutError):
        return True
    return isinstance(error, DBAPIError) and error.connection_invalidated


async def keep_trying[Result](
    save: Callable[[], Result],
    what: str,
    sleep: Callable[[float], Awaitable[object]] = asyncio.sleep,
) -> Result:
    """Corre `save` en un hilo y lo repite, con espera exponencial, mientras la base esté caída.

    `what` describe el mensaje en el log. Devuelve lo que devuelve `save`. Un error que no es
    de conexión se propaga sin reintentar: repetirlo daría el mismo error. `sleep` se puede
    cambiar en las pruebas para no esperar de verdad.
    """
    wait_s = RETRY_FIRST_WAIT_S
    while True:
        try:
            # La BD es síncrona: en un hilo, para no frenar el bucle de aiomqtt.
            return await asyncio.to_thread(save)
        except Exception as error:
            if not is_transient(error):
                raise
            log.warning(
                "La base no responde al guardar %s (%s); reintento en %.0f s",
                what,
                type(error).__name__,
                wait_s,
            )
        await sleep(wait_s)
        wait_s = min(wait_s * 2, RETRY_MAX_WAIT_S)
