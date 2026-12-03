"""Agregados del histórico: elegir el intervalo y resumir cada uno en promedio, mínimo y máximo.

Funciones puras, sin base de datos, para probar los bordes sin montar lecturas.
"""

import statistics
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from .schemas import HistoryInterval, HistoryPoint, HistorySummary

# `datos-api.md` y `modelo-datos.md`: el histórico cubre hasta 90 días, con puntos de 5 min
# hasta 6 h, de 1 h hasta 7 días y de 1 d después. Así una consulta nunca pasa de ~500 puntos.
MAX_HISTORY_RANGE = timedelta(days=90)
# [PROVISIONAL] Las gráficas de las páginas miran también la última hora o las últimas 6 h: con
# puntos horarios una ventana corta quedaba en uno o dos puntos. 6 h a 5 min son 72 puntos.
FIVE_MINUTES_UP_TO = timedelta(hours=6)
HOURLY_UP_TO = timedelta(days=7)
INTERVAL_STEPS: dict[HistoryInterval, timedelta] = {
    "5m": timedelta(minutes=5),
    "1h": timedelta(hours=1),
    "1d": timedelta(days=1),
}
# El promedio se redondea a la precisión de las columnas (`NUMERIC(5, 2)`).
AVG_DECIMALS = 2


class InvalidRangeError(ValueError):
    """El rango pedido está invertido o pasa del máximo."""


def choose_interval(start: datetime, end: datetime) -> HistoryInterval:
    """Intervalo de los puntos según el largo del rango. Lanza `InvalidRangeError`."""
    if start > end:
        raise InvalidRangeError("La fecha inicial es posterior a la final")
    if end - start > MAX_HISTORY_RANGE:
        raise InvalidRangeError(f"El rango no puede pasar de {MAX_HISTORY_RANGE.days} días")
    if end - start <= FIVE_MINUTES_UP_TO:
        return "5m"
    return "1h" if end - start <= HOURLY_UP_TO else "1d"


def bucket_start(moment: datetime, step: timedelta) -> datetime:
    """Inicio del intervalo que contiene `moment`, contado desde la medianoche UTC."""
    step_s = int(step.total_seconds())
    return datetime.fromtimestamp(int(moment.timestamp()) // step_s * step_s, UTC)


def aggregate(
    values: Sequence[tuple[datetime, float]], step: timedelta
) -> tuple[list[HistoryPoint], HistorySummary]:
    """Agrupa `(hora, valor)` en intervalos de `step`, en orden. Un intervalo sin lecturas no
    aparece: la web dibuja el hueco en vez de inventar un valor."""
    buckets: dict[datetime, list[float]] = {}
    for moment, value in values:
        buckets.setdefault(bucket_start(moment, step), []).append(value)
    points = [
        HistoryPoint(ts=ts, avg=_mean(group), min=min(group), max=max(group))
        for ts, group in sorted(buckets.items())
    ]
    every = [value for _, value in values]
    summary = HistorySummary(
        avg=_mean(every) if every else None,
        min=min(every, default=None),
        max=max(every, default=None),
    )
    return points, summary


def _mean(values: Sequence[float]) -> float:
    return round(statistics.fmean(values), AVG_DECIMALS)
