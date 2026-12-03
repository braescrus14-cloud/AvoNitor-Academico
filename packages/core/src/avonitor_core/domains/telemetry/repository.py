"""Consultas del dominio telemetry."""

import operator
import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import case, func, literal_column, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import ManualReading, RejectedReading, TelemetryReading

# Operadores de `alert_rules.operator` como comparaciones de SQLAlchemy.
COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


class TelemetryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_message(
        self, node_id: uuid.UUID, observed_at: datetime, seq: int | None
    ) -> TelemetryReading | None:
        """Busca una lectura con la misma huella que un reenvío de QoS 1."""
        same_seq = TelemetryReading.seq.is_(None) if seq is None else TelemetryReading.seq == seq
        query = select(TelemetryReading).where(
            TelemetryReading.node_id == node_id,
            TelemetryReading.observed_at == observed_at,
            same_seq,
        )
        return self.session.scalar(query)

    def add_reading(self, reading: TelemetryReading) -> tuple[TelemetryReading, bool]:
        """Guarda una lectura del nodo y dice si ya estaba (`True`).

        Cada servidor corre su ingestor: si los dos reciben el mismo mensaje, ambos pueden
        buscarlo, no verlo y guardarlo a la vez. La restricción única frena al segundo, y su
        lectura es la que ya guardó el otro. Cualquier otro rechazo de la base se propaga.
        """
        try:
            return self.add(reading), False
        except IntegrityError:
            self.session.rollback()
            existing = self.find_message(reading.node_id, reading.observed_at, reading.seq)
            if existing is None:
                raise
            return existing, True

    def latest(self, node_id: uuid.UUID, limit: int) -> list[TelemetryReading]:
        query = (
            select(TelemetryReading)
            .where(TelemetryReading.node_id == node_id)
            .order_by(TelemetryReading.observed_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(query))

    def latest_after(
        self, node_id: uuid.UUID, limit: int, after: datetime | None
    ) -> list[TelemetryReading]:
        """Las `limit` lecturas más recientes, posteriores a `after` si se da, de la más
        nueva a la más vieja."""
        query = select(TelemetryReading).where(TelemetryReading.node_id == node_id)
        if after is not None:
            query = query.where(TelemetryReading.observed_at > after)
        query = query.order_by(TelemetryReading.observed_at.desc()).limit(limit)
        return list(self.session.scalars(query))

    def latest_rejection(
        self, mqtt_farm_id: str, mqtt_node_id: str, since: datetime
    ) -> RejectedReading | None:
        """El último mensaje descartado de ese tópico desde `since`. Va por los ids del tópico y
        no por el UUID: así también aparece un mensaje de un nodo que el ingestor no reconoció."""
        query = (
            select(RejectedReading)
            .where(
                RejectedReading.mqtt_farm_id == mqtt_farm_id,
                RejectedReading.mqtt_node_id == mqtt_node_id,
                RejectedReading.received_at >= since,
            )
            .order_by(RejectedReading.received_at.desc())
            .limit(1)
        )
        return self.session.scalar(query)

    def exists_after(
        self, node_id: uuid.UUID, after: datetime, variable: str, compare: str, value: Decimal
    ) -> bool:
        """Si hay una lectura posterior a `after` con `variable compare value`. `variable` y
        `compare` ya vienen validados (`alert_rules` los limita con CHECK)."""
        column = getattr(TelemetryReading, variable)
        query = (
            select(TelemetryReading.id)
            .where(TelemetryReading.node_id == node_id, TelemetryReading.observed_at > after)
            .where(COMPARISONS[compare](column, value))
            .limit(1)
        )
        return self.session.scalar(query) is not None

    def values_between(
        self, node_id: uuid.UUID, variable: str, start: datetime, end: datetime
    ) -> list[tuple[datetime, Decimal | bool]]:
        """`(observed_at, valor)` de una variable entre `start` y `end`, sin los nulos.

        `variable` ya viene validada contra `TelemetryVariable`: es el nombre de una columna.
        """
        column = getattr(TelemetryReading, variable)
        query = (
            select(TelemetryReading.observed_at, column)
            .where(
                TelemetryReading.node_id == node_id,
                TelemetryReading.observed_at.between(start, end),
                column.is_not(None),
            )
            .order_by(TelemetryReading.observed_at)
        )
        return [(row[0], row[1]) for row in self.session.execute(query)]

    def hourly_aggregates(
        self, node_id: uuid.UUID, start: datetime, end: datetime
    ) -> list[tuple[Any, int, Any, Any, Any, Any, Any, Any]]:
        """Lecturas con `observed_at` en `(start, end]`, agrupadas por hora en una consulta.

        Cada fila es `(inicio, lecturas, suelo, temperatura, humedad, luz, suelo mínimo, suelo
        máximo)`: `inicio` es el
        comienzo de la hora en punto que contiene `observed_at` menos un instante, así que el
        grupo es `(inicio, inicio + 1 h]`. Los promedios ignoran los nulos; la luz es la
        fracción de las lecturas que la reportaron. `inicio` llega como `datetime` en
        PostgreSQL y como texto en SQLite.
        """
        bucket = _hour_bucket(self.session.get_bind().dialect.name).label("bucket")
        light = case(
            (TelemetryReading.light_detected.is_(True), 1.0),
            (TelemetryReading.light_detected.is_(False), 0.0),
        )
        query = (
            select(
                bucket,
                func.count(),
                func.avg(TelemetryReading.soil_moisture_pct),
                func.avg(TelemetryReading.air_temperature_c),
                func.avg(TelemetryReading.air_humidity_pct),
                func.avg(light),
                func.min(TelemetryReading.soil_moisture_pct),
                func.max(TelemetryReading.soil_moisture_pct),
            )
            .where(
                TelemetryReading.node_id == node_id,
                TelemetryReading.observed_at > start,
                TelemetryReading.observed_at <= end,
            )
            .group_by(bucket)
            .order_by(bucket)
        )
        return [tuple(row) for row in self.session.execute(query)]

    def count_since(self, node_id: uuid.UUID, since: datetime) -> int:
        query = select(func.count()).where(
            TelemetryReading.node_id == node_id, TelemetryReading.observed_at >= since
        )
        return self.session.scalar(query) or 0

    def summary_between(
        self, node_id: uuid.UUID, variable: str, start: datetime, end: datetime
    ) -> tuple[Any, Any, Any]:
        """`(promedio, mínimo, máximo)` de una variable entre `start` y `end`, en una consulta.

        `light_detected` se cuenta como 1 con luz y 0 sin ella. `variable` ya viene validada
        contra `TelemetryVariable`: es el nombre de una columna.
        """
        column = getattr(TelemetryReading, variable)
        value = (
            case((column.is_(True), 1.0), (column.is_(False), 0.0))
            if variable == "light_detected"
            else column
        )
        query = select(func.avg(value), func.min(value), func.max(value)).where(
            TelemetryReading.node_id == node_id,
            TelemetryReading.observed_at.between(start, end),
            column.is_not(None),
        )
        return tuple(self.session.execute(query).one())

    def seqs_since(self, node_id: uuid.UUID, since: datetime) -> list[int]:
        """`seq` de las lecturas desde `since`, en orden de medición. Omite las que no traen."""
        query = (
            select(TelemetryReading.seq)
            .where(
                TelemetryReading.node_id == node_id,
                TelemetryReading.observed_at >= since,
                TelemetryReading.seq.is_not(None),
            )
            .order_by(TelemetryReading.observed_at)
        )
        return list(self.session.scalars(query))

    def count_manual_readings_in_plot(self, plot_id: uuid.UUID) -> int:
        query = select(func.count()).where(ManualReading.plot_id == plot_id)
        return self.session.scalar(query) or 0

    def manual_readings(
        self,
        farm_ids: Sequence[uuid.UUID],
        variable: str,
        limit: int,
        node_id: uuid.UUID | None = None,
    ) -> list[ManualReading]:
        """Lecturas manuales de esas fincas, de la medida más reciente a la más vieja."""
        query = select(ManualReading).where(
            ManualReading.farm_id.in_(farm_ids), ManualReading.variable == variable
        )
        if node_id is not None:
            query = query.where(ManualReading.node_id == node_id)
        query = query.order_by(ManualReading.measured_at.desc(), ManualReading.id.desc())
        return list(self.session.scalars(query.limit(limit)))

    def add[Entity: TelemetryReading | RejectedReading | ManualReading](
        self, entity: Entity
    ) -> Entity:
        self.session.add(entity)
        self.session.commit()
        self.session.refresh(entity)
        return entity


def _hour_bucket(dialect: str) -> Any:
    """Inicio de la hora de `observed_at` menos un instante, en SQL de cada dialecto.

    Restar el instante deja una lectura de las 13:00:00 en la hora que termina a las 13:00,
    como pide `(h − 1 h, h]`. En PostgreSQL, `date_bin` cuenta desde un origen en UTC y no
    depende de la zona de la sesión (`date_trunc` sí); el instante es 1 µs, la precisión de
    `timestamptz`. SQLite (el de las pruebas) guarda la hora UTC como texto y su `strftime`
    resuelve milisegundos: ahí el instante es 1 ms, de sobra para `telemetry.v2`, que envía
    segundos.
    """
    if dialect == "postgresql":
        return func.date_bin(
            literal_column("interval '1 hour'"),
            TelemetryReading.observed_at - literal_column("interval '1 microsecond'"),
            literal_column("timestamptz '2000-01-01 00:00:00+00'"),
        )
    if dialect == "sqlite":
        return func.strftime("%Y-%m-%d %H:00:00", TelemetryReading.observed_at, "-0.001 seconds")
    raise NotImplementedError(f"La telemetría no sabe agrupar por hora en {dialect}")
