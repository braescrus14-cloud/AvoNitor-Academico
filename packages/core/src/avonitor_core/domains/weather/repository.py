"""Consultas del dominio weather."""

import uuid
from collections.abc import Callable, Collection
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from avonitor_core.utc import as_utc

from .models import WeatherRecord, WeatherServiceCheck

# `INSERT … ON CONFLICT` es propio de cada dialecto. PostgreSQL en producción y SQLite en
# las pruebas.
_INSERTS: dict[str, Callable[..., Any]] = {
    "postgresql": postgresql.insert,
    "sqlite": sqlite.insert,
}
# Columnas que el proveedor puede corregir en una observación ya guardada.
_CORRECTABLE = (
    "temperature_c",
    "air_humidity_pct",
    "precipitation_mm",
    "precipitation_probability_pct",
    "wind_speed_ms",
    "et0_mm",
    "fetched_at",
)


class WeatherRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_observations(self, rows: list[dict[str, Any]]) -> None:
        """Guarda las observaciones y actualiza las que ya estaban, en una sola sentencia.

        Leer y luego insertar chocaba con el índice único cuando dos consultas de la misma
        finca guardaban la misma hora a la vez; `ON CONFLICT` lo resuelve la base de datos.
        """
        if not rows:
            return
        statement = self._insert(rows)
        statement = statement.on_conflict_do_update(
            index_elements=["farm_id", "source", "observed_at"],
            # Debe coincidir con el `WHERE` de `uq_weather_records_observation`.
            index_where=WeatherRecord.record_type == "observation",
            set_={column: statement.excluded[column] for column in _CORRECTABLE},
        )
        self.session.execute(statement)

    def insert_forecasts(self, rows: list[dict[str, Any]]) -> None:
        """Guarda los pronósticos; los de una emisión ya guardada se dejan como estaban.

        Un pronóstico es el que el proveedor dio en `forecast_issued_at`: si otra consulta
        con la misma emisión ya lo guardó, no hay nada que corregir.
        """
        if not rows:
            return
        statement = self._insert(rows).on_conflict_do_nothing(
            index_elements=["farm_id", "source", "forecast_issued_at", "observed_at"],
            # Debe coincidir con el `WHERE` de `uq_weather_records_forecast`.
            index_where=WeatherRecord.record_type == "forecast",
        )
        self.session.execute(statement)

    def last_fetched_at(self, farm_id: uuid.UUID, source: str) -> datetime | None:
        query = select(func.max(WeatherRecord.fetched_at)).where(
            WeatherRecord.farm_id == farm_id, WeatherRecord.source == source
        )
        moment = self.session.scalar(query)
        return None if moment is None else as_utc(moment)

    def last_observed_at(self, farm_id: uuid.UUID, source: str) -> datetime | None:
        """Final de la última hora observada de la finca. `None` si no hay ninguna."""
        query = select(func.max(WeatherRecord.observed_at)).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "observation",
        )
        moment = self.session.scalar(query)
        return None if moment is None else as_utc(moment)

    def rain_between(
        self, farm_id: uuid.UUID, source: str, start: datetime, end: datetime
    ) -> Decimal | None:
        """Lluvia observada en las horas que terminan en `(start, end]`. `None` sin horas."""
        query = select(func.sum(WeatherRecord.precipitation_mm)).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "observation",
            WeatherRecord.observed_at > start,
            WeatherRecord.observed_at <= end,
        )
        return self.session.scalar(query)

    def max_probability(
        self, farm_id: uuid.UUID, source: str, issued_at: datetime, end: datetime
    ) -> Decimal | None:
        """Mayor probabilidad de lluvia del pronóstico emitido en `issued_at`, hasta `end`."""
        query = select(func.max(WeatherRecord.precipitation_probability_pct)).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "forecast",
            WeatherRecord.forecast_issued_at == issued_at,
            WeatherRecord.observed_at <= end,
        )
        return self.session.scalar(query)

    def observations_between(
        self, farm_id: uuid.UUID, source: str, start: datetime, end: datetime
    ) -> list[tuple[datetime, Decimal | None, Decimal | None]]:
        """`(observed_at, lluvia, ET0)` de las horas observadas con marca en `[start, end]`."""
        query = (
            select(WeatherRecord.observed_at, WeatherRecord.precipitation_mm, WeatherRecord.et0_mm)
            .where(
                WeatherRecord.farm_id == farm_id,
                WeatherRecord.source == source,
                WeatherRecord.record_type == "observation",
                WeatherRecord.observed_at >= start,
                WeatherRecord.observed_at <= end,
            )
            .order_by(WeatherRecord.observed_at)
        )
        return [(as_utc(row[0]), row[1], row[2]) for row in self.session.execute(query)]

    def last_forecast_issued_at(
        self, farm_id: uuid.UUID, source: str, until: datetime
    ) -> datetime | None:
        """Emisión del último pronóstico de la finca hecho hasta `until`."""
        query = select(func.max(WeatherRecord.forecast_issued_at)).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "forecast",
            WeatherRecord.forecast_issued_at <= until,
        )
        moment = self.session.scalar(query)
        return None if moment is None else as_utc(moment)

    def forecast_totals(
        self, farm_id: uuid.UUID, source: str, issued_at: datetime, start: datetime, end: datetime
    ) -> tuple[Decimal | None, Decimal | None, int]:
        """`(lluvia sumada, mayor probabilidad, horas)` del pronóstico emitido en `issued_at`,
        en las horas con marca en `[start, end]`."""
        query = select(
            func.sum(WeatherRecord.precipitation_mm),
            func.max(WeatherRecord.precipitation_probability_pct),
            func.count(),
        ).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "forecast",
            WeatherRecord.forecast_issued_at == issued_at,
            WeatherRecord.observed_at >= start,
            WeatherRecord.observed_at <= end,
        )
        rain, probability, hours = self.session.execute(query).one()
        return rain, probability, hours

    def forecast_hours(
        self, farm_id: uuid.UUID, source: str, issued_at: datetime, start: datetime, end: datetime
    ) -> list[tuple[datetime, Decimal | None, Decimal | None, Decimal | None]]:
        """`(observed_at, lluvia, probabilidad, ET0)` de cada hora del pronóstico emitido en
        `issued_at`, con marca en `[start, end]`."""
        query = (
            select(
                WeatherRecord.observed_at,
                WeatherRecord.precipitation_mm,
                WeatherRecord.precipitation_probability_pct,
                WeatherRecord.et0_mm,
            )
            .where(
                WeatherRecord.farm_id == farm_id,
                WeatherRecord.source == source,
                WeatherRecord.record_type == "forecast",
                WeatherRecord.forecast_issued_at == issued_at,
                WeatherRecord.observed_at >= start,
                WeatherRecord.observed_at <= end,
            )
            .order_by(WeatherRecord.observed_at)
        )
        return [(as_utc(row[0]), row[1], row[2], row[3]) for row in self.session.execute(query)]

    def forecast_issues_between(
        self, farm_id: uuid.UUID, source: str, start: datetime, end: datetime
    ) -> list[datetime]:
        """Emisiones de los pronósticos de la finca hechos en `[start, end]`, de la más vieja a
        la más nueva."""
        query = (
            select(WeatherRecord.forecast_issued_at)
            .where(
                WeatherRecord.farm_id == farm_id,
                WeatherRecord.source == source,
                WeatherRecord.record_type == "forecast",
                WeatherRecord.forecast_issued_at >= start,
                WeatherRecord.forecast_issued_at <= end,
            )
            .distinct()
            .order_by(WeatherRecord.forecast_issued_at)
        )
        return [as_utc(moment) for moment in self.session.scalars(query)]

    def forecast_rows(
        self,
        farm_id: uuid.UUID,
        source: str,
        issues: Collection[datetime],
        start: datetime,
        end: datetime,
    ) -> list[tuple[datetime, datetime, Decimal | None, Decimal | None]]:
        """`(emisión, marca, lluvia, probabilidad)` de las horas con marca en `[start, end]` de
        los pronósticos emitidos en `issues`."""
        if not issues:
            return []
        query = select(
            WeatherRecord.forecast_issued_at,
            WeatherRecord.observed_at,
            WeatherRecord.precipitation_mm,
            WeatherRecord.precipitation_probability_pct,
        ).where(
            WeatherRecord.farm_id == farm_id,
            WeatherRecord.source == source,
            WeatherRecord.record_type == "forecast",
            WeatherRecord.forecast_issued_at.in_(list(issues)),
            WeatherRecord.observed_at >= start,
            WeatherRecord.observed_at <= end,
        )
        return [
            (as_utc(row[0]), as_utc(row[1]), row[2], row[3]) for row in self.session.execute(query)
        ]

    def delete_forecasts_issued_before(self, cutoff: datetime) -> int:
        """Borra los pronósticos de todas las fincas emitidos antes de `cutoff`. Devuelve
        cuántas filas borró. Las observaciones no se tocan."""
        result = self.session.execute(
            delete(WeatherRecord).where(
                WeatherRecord.record_type == "forecast",
                WeatherRecord.forecast_issued_at < cutoff,
            )
        )
        return result.rowcount or 0

    def recent_checks(self, provider: str, limit: int) -> list[WeatherServiceCheck]:
        query = (
            select(WeatherServiceCheck)
            .where(WeatherServiceCheck.provider == provider)
            .order_by(WeatherServiceCheck.checked_at.desc(), WeatherServiceCheck.id.desc())
            .limit(limit)
        )
        return list(self.session.scalars(query))

    def check_counts_since(self, provider: str, since: datetime) -> tuple[int, int]:
        """`(consultas, exitosas)` desde `since`."""
        query = select(func.count(), func.count().filter(WeatherServiceCheck.status == "ok")).where(
            WeatherServiceCheck.provider == provider, WeatherServiceCheck.checked_at >= since
        )
        total, ok = self.session.execute(query).one()
        return total, ok

    def last_success_at(self, provider: str) -> datetime | None:
        query = select(func.max(WeatherServiceCheck.checked_at)).where(
            WeatherServiceCheck.provider == provider, WeatherServiceCheck.status == "ok"
        )
        moment = self.session.scalar(query)
        return None if moment is None else as_utc(moment)

    def add(self, entity: WeatherServiceCheck) -> None:
        self.session.add(entity)

    def save(self) -> None:
        self.session.commit()

    def _insert(self, rows: list[dict[str, Any]]) -> Any:
        dialect = self.session.get_bind().dialect.name
        try:
            insert = _INSERTS[dialect]
        except KeyError:
            raise NotImplementedError(f"El clima no sabe guardar en {dialect}") from None
        return insert(WeatherRecord).values(rows)
