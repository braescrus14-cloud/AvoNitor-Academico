"""Historial de riego por hora: las features `irrigation_hours_24h` y `hours_since_irrigation`.

En `ml/` una hora está regada si en ella cayó agua de riego (`irrigation_mm > 0`). Aquí el
agua no se mide, así que se deduce de las órdenes `start` y sus acks:

- **Solo cuenta lo que el nodo aceptó.** Una orden sin ack `accepted` (pendiente, rechazada
  o vencida) no abrió la válvula.
- **Empieza** con el primer `accepted`, no en `issued_at`: si el broker o el ingestor
  estuvieron caídos, la orden sale después de emitirse (`modelo-datos.md`: «el inicio real es
  el `received_at` del evento `accepted`»).
- **Termina** en lo primero que ocurra: `finished_at` (cierre registrado por el core), el
  primer ack `completed`, o `inicio + duration_s`, porque el nodo corta el relé al cumplirla
  aunque se pierda la conexión (salvaguarda del firmware). Una orden en curso cuenta hasta
  ahí.
- Una hora `[h, h + 1 h)` está regada si se cruza con ese intervalo un tiempo mayor que cero.

Un **riego a mano** (`hand_waterings`: manguera o regadera, sin la válvula) también cuenta: la
hora de `watered_at` queda regada siempre, para que el detector de calidad y el modelo vean el
agua. Con `duration_min`, sus segundos se suman como los de una orden, desde `watered_at`. Sin
duración no se inventa una: la hora va regada pero no suma segundos (`irrigated_s` puede ser
0 en una hora regada). Los litros no cambian la serie.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from avonitor_core.utc import as_utc

HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class AcceptedStart:
    """Una orden `start` que el nodo aceptó, con lo que dicen sus acks."""

    accepted_at: datetime
    duration_s: int
    completed_at: datetime | None
    finished_at: datetime | None


@dataclass(frozen=True)
class HandWateringSpan:
    """Un riego a mano: cuándo empezó y, si se anotó, cuántos minutos duró."""

    watered_at: datetime
    duration_min: int | None


def hand_watering_interval(watering: HandWateringSpan) -> tuple[datetime, datetime]:
    """`[inicio, fin)` de un riego a mano, en UTC; vacío si no se anotó la duración."""
    began = as_utc(watering.watered_at)
    return began, began + timedelta(minutes=watering.duration_min or 0)


def watering_interval(start: AcceptedStart) -> tuple[datetime, datetime]:
    """`[inicio, fin)` del riego de una orden aceptada, en UTC."""
    began = as_utc(start.accepted_at)
    ends = [began + timedelta(seconds=start.duration_s)]
    ends += [as_utc(moment) for moment in (start.completed_at, start.finished_at) if moment]
    return began, max(began, min(ends))


def floor_hour(moment: datetime) -> datetime:
    return as_utc(moment).replace(minute=0, second=0, microsecond=0)


def hours_between(start: datetime, end: datetime) -> list[datetime]:
    """Inicios de las horas UTC que tocan `[start, end)`."""
    hour, hours = floor_hour(start), []
    while hour < as_utc(end):
        hours.append(hour)
        hour += HOUR
    return hours


def seconds_by_hour(hours: list[datetime], intervals: list[tuple[datetime, datetime]]) -> list[int]:
    """Segundos regados en cada hora. Dos órdenes que se solapan no cuentan doble."""
    totals = []
    merged = _merge(intervals)
    for hour in hours:
        seconds = 0.0
        for began, ended in merged:
            overlap = min(ended, hour + HOUR) - max(began, hour)
            seconds += max(overlap.total_seconds(), 0.0)
        totals.append(round(seconds))
    return totals


def _merge(intervals: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    merged: list[tuple[datetime, datetime]] = []
    for began, ended in sorted(i for i in intervals if i[1] > i[0]):
        if merged and began <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], ended))
        else:
            merged.append((began, ended))
    return merged
