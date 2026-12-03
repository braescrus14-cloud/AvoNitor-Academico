"""Pide al core las alertas que faltan (RF-13, CU-12).

Corre en el ingestor porque las condiciones nacen aquí: el Last Will de un nodo, los acks y
las órdenes que vencen. Las reglas están en `avonitor_core.domains.alerts`.
"""

import logging
import uuid
from collections.abc import Callable
from datetime import datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from avonitor_core.domains.alerts.service import AlertService

log = logging.getLogger(__name__)


def raise_alerts(session_factory: Callable[[], Session], now: datetime) -> int:
    """Crea las alertas pendientes y devuelve cuántas creó."""
    with session_factory() as session:
        created = AlertService(session).raise_due(now)
    for alert in created:
        log.warning("Alerta %s: %s", alert.severity, alert.title)
    return len(created)


def raise_reading_alerts(session: Session, node_id: uuid.UUID, now: datetime) -> None:
    """Revisa los umbrales del nodo justo después de guardar su lectura (RNF-04: ≤ 10 s).

    La lectura ya quedó guardada: si la base falla aquí, no se reintenta el mensaje (sería un
    duplicado). Se registra y la revisión periódica (`raise_alerts`) crea la alerta después.
    """
    try:
        created = AlertService(session).raise_for_reading(node_id, now)
    except SQLAlchemyError:
        session.rollback()
        log.exception("No se revisaron los umbrales de la lectura del nodo %s", node_id)
        return
    for alert in created:
        log.warning("Alerta %s: %s", alert.severity, alert.title)
