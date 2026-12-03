"""Reglas del agua de una bomba: cuánta queda en la fuente y cuánto se regó cada día."""

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta, timezone

# Las fincas están en Colombia (UTC−5 todo el año, sin horario de verano): un «día» de riego
# va de medianoche a medianoche en esa hora. [PROVISIONAL] mientras haya fincas solo allí.
FARM_TIMEZONE = timezone(timedelta(hours=-5))


def available_l(measured_l: float, used_since_l: float) -> float:
    """Agua que queda: la medida menos lo regado desde la medición, nunca menos de cero.

    Es una estimación: no cuenta la recarga del pozo ni lo que se gasta fuera del riego, por
    eso la web pide medir de nuevo de vez en cuando.
    """
    return max(0.0, measured_l - used_since_l)


def available_pct(available: float, capacity_l: float | None) -> float | None:
    """Porcentaje de la capacidad que queda, de 0 a 100; `None` sin capacidad conocida."""
    if not capacity_l:
        return None
    return round(min(100.0, available / capacity_l * 100), 1)


def local_day(moment: datetime) -> date:
    """Día de la finca al que pertenece un instante."""
    return moment.astimezone(FARM_TIMEZONE).date()


def day_start(day: date) -> datetime:
    """Medianoche del día de la finca, en UTC."""
    return datetime(day.year, day.month, day.day, tzinfo=FARM_TIMEZONE).astimezone(UTC)


def liters_by_day(rows: Iterable[tuple[datetime, float]], days: list[date]) -> list[float]:
    """Litros de cada día de `days` (en ese orden), sumando las órdenes por el día en que se
    emitieron. Un día sin riego queda en cero; una orden fuera de `days` no se cuenta."""
    totals = dict.fromkeys(days, 0.0)
    for issued_at, liters in rows:
        day = local_day(issued_at)
        if day in totals:
            totals[day] += liters
    return [round(totals[day], 1) for day in days]
