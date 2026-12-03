"""Escucha a los nodos y entrega cada mensaje al dominio correspondiente de avonitor-core."""

import asyncio
import functools
import logging
import sys
from datetime import UTC, datetime

import aiomqtt

import avonitor_core.models  # noqa: F401  Registra las tablas de todos los dominios.
from avonitor_core.db import SessionLocal
from avonitor_ingestor import dispatcher
from avonitor_ingestor.alerting import raise_alerts
from avonitor_ingestor.config import settings
from avonitor_ingestor.handler import MessageHandler
from avonitor_ingestor.health import beat
from avonitor_ingestor.retry import keep_trying
from avonitor_ingestor.topics import SUBSCRIPTIONS

log = logging.getLogger("avonitor.ingestor")


async def receive(client: aiomqtt.Client, handler: MessageHandler) -> None:
    """Procesa los mensajes de los nodos uno por uno, para siempre."""
    async for message in client.messages:
        received_at = datetime.now(UTC)
        payload = message.payload
        if not isinstance(payload, bytes):
            payload = str(payload).encode()
        topic = str(message.topic)
        save = functools.partial(handler.handle, topic, payload, received_at)
        try:
            # Si la base se cae, se queda en este mensaje hasta que vuelva.
            outcome = await keep_trying(save, f"el mensaje de {topic}")
        except Exception:
            # Un error que no es de conexión no debe tumbar al ingestor.
            log.exception("No se pudo guardar el mensaje de %s", topic)
            continue
        log.debug("%s → %s", topic, outcome)


async def dispatch(client: aiomqtt.Client) -> None:
    """Publica las órdenes de riego por enviar cada `irrigation_dispatch_interval_s` (ADR 0008).

    QoS 1 y sin retener: una orden retenida le llegaría al nodo cada vez que se reconecte.
    """
    while True:
        due = functools.partial(dispatcher.due_messages, SessionLocal, datetime.now(UTC))
        try:
            messages = await keep_trying(due, "las órdenes de riego por enviar")
        except Exception:
            log.exception("No se pudieron leer las órdenes de riego por enviar")
            messages = []
        for topic, payload in messages:
            await client.publish(topic, payload, qos=1, retain=False)
            log.info("Orden de riego enviada a %s", topic)
        await asyncio.sleep(settings.irrigation_dispatch_interval_s)


async def watch_alerts() -> None:
    """Crea las alertas que faltan cada `alert_check_interval_s`. No usa el broker: si la base
    falla, lo registra y sigue con la próxima vuelta."""
    while True:
        check = functools.partial(raise_alerts, SessionLocal, datetime.now(UTC))
        try:
            await keep_trying(check, "las alertas")
        except Exception:
            log.exception("No se pudieron revisar las alertas")
        await asyncio.sleep(settings.alert_check_interval_s)


async def main() -> None:
    """Se conecta al broker, se suscribe, recibe mensajes y envía órdenes, para siempre."""
    while True:
        try:
            # Sesión persistente con un id fijo: mientras el ingestor está desconectado, el
            # broker guarda los mensajes QoS 1 de sus suscripciones y los entrega al volver.
            async with aiomqtt.Client(
                settings.mqtt_host,
                settings.mqtt_port,
                username=settings.mqtt_username or None,
                password=settings.mqtt_password or None,
                tls_context=settings.tls_context(),
                identifier=settings.mqtt_client_id,
                protocol=aiomqtt.ProtocolVersion.V311,
                clean_session=False,
            ) as client:
                for topic in SUBSCRIPTIONS:
                    await client.subscribe(topic, qos=1)
                log.info(
                    "Conectado a %s:%s (%s)",
                    settings.mqtt_host,
                    settings.mqtt_port,
                    "TLS" if settings.mqtt_tls else "sin cifrar",
                )
                # Si una tarea pierde el broker, las demás se cancelan y se reconecta.
                async with asyncio.TaskGroup() as tasks:
                    tasks.create_task(receive(client, MessageHandler(SessionLocal)))
                    tasks.create_task(dispatch(client))
                    tasks.create_task(watch_alerts())
                    # Solo late mientras hay broker: al perderlo se cancela con las demás.
                    tasks.create_task(beat())
        except* aiomqtt.MqttError as errors:
            log.error("Sin conexión con el broker (%s); reintento en 5 s", errors.exceptions[0])
            await asyncio.sleep(5)


def run() -> None:
    """Punto de entrada del comando `avonitor-ingestor`."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # aiomqtt necesita add_reader/add_writer, que el bucle por defecto de Windows (Proactor)
    # no tiene. En Linux (el contenedor) ya se usa el de selectores.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(main(), loop_factory=loop_factory)


if __name__ == "__main__":
    run()
