"""Casos de uso de la telemetría. Recibe el nodo ya resuelto a UUID: no llama a devices."""

import statistics
import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from avonitor_core.numbers import as_float
from avonitor_core.utc import as_utc

from .calibration_service import SoilCalibrationService
from .history import (
    AVG_DECIMALS,
    INTERVAL_STEPS,
    InvalidRangeError,
    aggregate,
    choose_interval,
)
from .models import ManualReading, RejectedReading, TelemetryReading
from .repository import TelemetryRepository
from .schemas import (
    HistorySummary,
    HourlyReading,
    ManualReadingCreate,
    ManualReadingRead,
    ManualVariable,
    PacketLossRead,
    RecentReading,
    RecentReadings,
    RecordOutcome,
    RejectedReadingCreate,
    RejectedReadingRead,
    TelemetryReadingCreate,
    TelemetryReadingRead,
    TelemetryVariable,
    VariableHistory,
)

# Unidad de cada variable en el histórico. La luz es la fracción de lecturas con luz.
VARIABLE_UNITS: dict[TelemetryVariable, str] = {
    "soil_moisture_pct": "%",
    "air_temperature_c": "°C",
    "air_humidity_pct": "%",
    "light_detected": "fracción",
}

HOUR = timedelta(hours=1)
# El modelo de riego mira 721 h (30 días y una hora, `docs/ml/modelos.md` §7.1); 31 días le
# dan margen sin permitir una consulta que recorra todo el historial.
MAX_HOURLY_RANGE = timedelta(days=31)


def count_missing(seqs: Sequence[int]) -> int:
    """Cuenta los `seq` que faltan entre lecturas consecutivas.

    El contador se reinicia a cero cuando el nodo arranca (`modelo-datos.md` §9.5), así que
    un `seq` menor o igual al anterior empieza una racha nueva y no cuenta como pérdida.
    """
    return sum(cur - prev - 1 for prev, cur in zip(seqs, seqs[1:], strict=False) if cur > prev)


def typical_interval_s(moments: Sequence[datetime]) -> int | None:
    """Separación típica (mediana) entre lecturas consecutivas, en segundos.

    La mediana no se mueve por una lectura perdida ni por un reinicio del nodo.
    """
    gaps = [(b - a).total_seconds() for a, b in zip(moments, moments[1:], strict=False)]
    positive = [gap for gap in gaps if gap > 0]
    return round(statistics.median(positive)) if positive else None


class InvalidManualReadingError(ValueError):
    """La lectura manual no se puede guardar: se tomó en el futuro."""


class TelemetryService:
    """Única puerta de entrada al dominio telemetry."""

    def __init__(self, session: Session) -> None:
        self.repository = TelemetryRepository(session)
        self.calibration = SoilCalibrationService(session)

    def record_reading(self, data: TelemetryReadingCreate) -> RecordOutcome:
        """Guarda una lectura, o la reconoce como reenvío de QoS 1 si ya está.

        Un reenvío trae el mismo `ts` y el mismo `seq` del mensaje original, y no se guarda
        dos veces. Dos lecturas reales del nodo no comparten `ts`, ni siquiera tras un
        reinicio que vuelve `seq` a cero.
        """
        # El porcentaje sale de la calibración del nodo si tiene una (ADR 0015).
        data = self.calibration.apply(data)
        existing = self.repository.find_message(data.node_id, data.observed_at, data.seq)
        if existing is not None:
            return RecordOutcome(reading_id=existing.id, duplicate=True)
        reading, duplicate = self.repository.add_reading(TelemetryReading(**data.model_dump()))
        return RecordOutcome(reading_id=reading.id, duplicate=duplicate)

    def reject_reading(self, data: RejectedReadingCreate) -> None:
        """Registra un mensaje descartado y su motivo (RF-21)."""
        self.repository.add(RejectedReading(**data.model_dump()))

    def record_manual_reading(self, data: ManualReadingCreate, now: datetime) -> ManualReadingRead:
        """Guarda una lectura anotada a mano (pH). Quien llama ya revisó que la persona ve la
        finca y que el nodo es de ella; la FK compuesta lo vuelve a exigir.

        Lanza `InvalidManualReadingError` si `measured_at` es posterior a `now`. Una hora sin
        zona se toma como UTC.
        """
        measured_at = as_utc(data.measured_at)
        if measured_at > as_utc(now):
            raise InvalidManualReadingError("La fecha de la medición no puede ser futura")
        reading = ManualReading(**data.model_dump(exclude={"measured_at"}), measured_at=measured_at)
        return ManualReadingRead.model_validate(self.repository.add(reading))

    def manual_readings_in_plot(self, plot_id: uuid.UUID) -> int:
        """Cuántas lecturas anotadas a mano citan el lote (las de pH pueden ir por lote)."""
        return self.repository.count_manual_readings_in_plot(plot_id)

    def manual_readings(
        self,
        farm_ids: Sequence[uuid.UUID],
        variable: ManualVariable,
        limit: int,
        node_id: uuid.UUID | None = None,
    ) -> list[ManualReadingRead]:
        """Últimas lecturas manuales de esas fincas (y de ese nodo, si se da), de la tomada
        más recientemente a la más vieja. Quien llama decide qué fincas ve el usuario."""
        if not farm_ids:
            return []
        rows = self.repository.manual_readings(farm_ids, variable, limit, node_id)
        return [ManualReadingRead.model_validate(row) for row in rows]

    def latest_readings(self, node_id: uuid.UUID, limit: int = 20) -> list[TelemetryReadingRead]:
        """Últimas lecturas del nodo, de la más reciente a la más antigua."""
        readings = self.repository.latest(node_id, limit)
        return [TelemetryReadingRead.model_validate(r) for r in readings]

    def latest_rejection(
        self, mqtt_farm_id: str, mqtt_node_id: str, since: datetime
    ) -> RejectedReadingRead | None:
        """El último mensaje de ese nodo que el ingestor descartó desde `since`, con el motivo."""
        row = self.repository.latest_rejection(mqtt_farm_id, mqtt_node_id, as_utc(since))
        return None if row is None else RejectedReadingRead.model_validate(row)

    def has_reading_after(
        self, node_id: uuid.UUID, after: datetime, variable: str, compare: str, value: Decimal
    ) -> bool:
        """Si el nodo mandó, después de `after`, una lectura con `variable compare value`
        (por ejemplo, `soil_moisture_pct > 45`). Las alertas por umbral lo usan para saber si
        la variable volvió a la normalidad."""
        return self.repository.exists_after(node_id, as_utc(after), variable, compare, value)

    def count_readings(self, node_id: uuid.UUID, since: datetime) -> int:
        """Lecturas del nodo medidas desde `since`, con `seq` o sin él."""
        return self.repository.count_since(node_id, as_utc(since))

    def packet_loss(self, node_id: uuid.UUID, since: datetime) -> PacketLossRead:
        """Estima la pérdida de mensajes desde `since` por los huecos de `seq`."""
        seqs = self.repository.seqs_since(node_id, since)
        missing = count_missing(seqs)
        expected = len(seqs) + missing
        loss_pct = None if expected == 0 else round(100 * missing / expected, 2)
        return PacketLossRead(received=len(seqs), missing=missing, loss_pct=loss_pct)

    def recent_readings(
        self, node_id: uuid.UUID, limit: int, after: datetime | None = None
    ) -> RecentReadings:
        """Las últimas `limit` lecturas crudas, en orden cronológico (`GET /telemetry/recent`).

        Con `after`, solo las posteriores a esa hora: la web pide cada 5 s lo nuevo. Una
        hora sin zona se toma como UTC.
        """
        after = None if after is None else as_utc(after)
        rows = reversed(self.repository.latest_after(node_id, limit, after))
        readings = [_recent(row) for row in rows]
        return RecentReadings(
            interval_s=typical_interval_s([r.ts for r in readings]), readings=readings
        )

    def history(
        self, node_id: uuid.UUID, variable: TelemetryVariable, start: datetime, end: datetime
    ) -> VariableHistory:
        """Promedio, mínimo y máximo de una variable por intervalo (`GET /telemetry/history`).

        Lanza `InvalidRangeError` si `start > end` o el rango pasa de 90 días. Una hora sin
        zona se toma como UTC.
        """
        start, end = as_utc(start), as_utc(end)
        interval = choose_interval(start, end)
        rows = self.repository.values_between(node_id, variable, start, end)
        values = [(as_utc(moment), float(value)) for moment, value in rows]
        points, summary = aggregate(values, INTERVAL_STEPS[interval])
        return VariableHistory(
            variable=variable,
            unit=VARIABLE_UNITS[variable],
            interval=interval,
            points=points,
            summary=summary,
        )

    def variable_summary(
        self, node_id: uuid.UUID, variable: TelemetryVariable, start: datetime, end: datetime
    ) -> HistorySummary:
        """Promedio, mínimo y máximo de una variable entre `start` y `end` (los dos incluidos),
        como el `summary` del histórico pero sin traer las lecturas. Sin lecturas, los tres son
        `None`. Quien llama limita el rango (los reportes, a 90 días)."""
        avg, low, high = self.repository.summary_between(
            node_id, variable, as_utc(start), as_utc(end)
        )
        return HistorySummary(
            avg=None if avg is None else round(float(avg), AVG_DECIMALS),
            min=as_float(low),
            max=as_float(high),
        )

    def hourly_readings(
        self, node_id: uuid.UUID, first_hour: datetime, last_hour: datetime
    ) -> list[HourlyReading]:
        """Una fila por hora en punto de `first_hour` a `last_hour` (las dos incluidas).

        La fila de la hora `h` resume las lecturas con `observed_at` en `(h − 1 h, h]`, como
        las arma `ml/` (`docs/ml/modelos.md` §7.1). Una hora sin lecturas sale igual, con
        `readings=0` y los valores en `None`: el modelo necesita la rejilla sin huecos. Lanza
        `InvalidRangeError` si las horas no son en punto, están invertidas o abarcan más de
        `MAX_HOURLY_RANGE`.
        """
        first_hour, last_hour = as_utc(first_hour), as_utc(last_hour)
        if first_hour != _floor_hour(first_hour) or last_hour != _floor_hour(last_hour):
            raise InvalidRangeError("Las horas deben ser en punto")
        if not timedelta(0) <= last_hour - first_hour <= MAX_HOURLY_RANGE:
            raise InvalidRangeError(
                f"El rango de horas debe ir hacia adelante y no pasar de {MAX_HOURLY_RANGE.days}"
                " días"
            )
        rows = self.repository.hourly_aggregates(node_id, first_hour - HOUR, last_hour)
        found = {_bucket_hour(row[0]) + HOUR: row for row in rows}
        hours = [first_hour + step * HOUR for step in range((last_hour - first_hour) // HOUR + 1)]
        return [_hourly(hour, found.get(hour)) for hour in hours]


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _bucket_hour(value: datetime | str) -> datetime:
    # SQLite devuelve el texto de `strftime`; PostgreSQL, un `datetime` con zona.
    return as_utc(datetime.fromisoformat(value) if isinstance(value, str) else value)


def _hourly(hour: datetime, row: tuple | None) -> HourlyReading:
    if row is None:
        return HourlyReading(
            hour=hour,
            readings=0,
            soil_moisture_pct=None,
            air_temperature_c=None,
            air_humidity_pct=None,
            light_detected=None,
        )
    _, readings, soil, temperature, humidity, light, soil_low, soil_high = row
    return HourlyReading(
        hour=hour,
        readings=readings,
        soil_moisture_pct=_mean(soil),
        soil_moisture_min_pct=_mean(soil_low),
        soil_moisture_max_pct=_mean(soil_high),
        air_temperature_c=_mean(temperature),
        air_humidity_pct=_mean(humidity),
        light_detected=None if light is None else float(light),
    )


def _mean(value: object) -> float | None:
    # PostgreSQL promedia NUMERIC como `Decimal`; SQLite, como float. Sin redondear: quien lo
    # use redondea una sola vez (el riego, a 0,1 como `ml/`), sin acumular dos redondeos.
    return None if value is None else float(value)


def _recent(row: TelemetryReading) -> RecentReading:
    return RecentReading(
        seq=row.seq,
        ts=as_utc(row.observed_at),
        soil_moisture_pct=as_float(row.soil_moisture_pct),
        air_temperature_c=as_float(row.air_temperature_c),
        air_humidity_pct=as_float(row.air_humidity_pct),
        light_detected=row.light_detected,
    )
