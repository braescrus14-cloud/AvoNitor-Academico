"""La calibración de la sonda del suelo de cada nodo: guardarla, aplicarla y ajustarla sola.

Ver el ADR 0015. El core calcula `soil_moisture_pct` desde `soil_adc_raw` con la calibración
del nodo; sin calibración propia, deja el porcentaje que mandó el nodo (que ya usa la de
fábrica). Cada corrida programada baja el punto mojado si el suelo se mojó más de lo que la
calibración admite (`calibration.learned_wet_adc`) y recalcula las lecturas guardadas.
"""

import logging
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import Numeric, case, cast, func, select, update
from sqlalchemy.orm import Session

from avonitor_core.utc import as_utc

from .calibration import (
    FIRMWARE_DRY_ADC,
    FIRMWARE_WET_ADC,
    LEARN_WINDOW_DAYS,
    PCT_DECIMALS,
    learned_wet_adc,
    soil_pct,
)
from .models import SoilCalibration, TelemetryReading
from .schemas import SoilCalibrationRead, SoilCalibrationValues, TelemetryReadingCreate

logger = logging.getLogger(__name__)


class SoilCalibrationService:
    """Calibración por nodo (tabla `soil_calibrations`)."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def calibration(self, node_id: uuid.UUID) -> SoilCalibrationRead:
        """La calibración en uso; la de fábrica (`source=firmware`) si el nodo no tiene una."""
        row = self.session.get(SoilCalibration, node_id)
        if row is None:
            return SoilCalibrationRead(
                node_id=node_id,
                dry_adc=FIRMWARE_DRY_ADC,
                wet_adc=FIRMWARE_WET_ADC,
                source="firmware",
            )
        return SoilCalibrationRead.model_validate(row, from_attributes=True)

    def apply(self, data: TelemetryReadingCreate) -> TelemetryReadingCreate:
        """La lectura con el porcentaje de la calibración del nodo, si tiene una y llegó el ADC.

        Una sonda que el nodo marcó como inválida (sin porcentaje) sigue sin porcentaje.
        """
        if data.soil_adc_raw is None or data.soil_moisture_pct is None:
            return data
        row = self.session.get(SoilCalibration, data.node_id)
        if row is None:
            return data
        pct = soil_pct(data.soil_adc_raw, row.dry_adc, row.wet_adc)
        return data.model_copy(update={"soil_moisture_pct": pct})

    def set_manual(
        self, node_id: uuid.UUID, values: SoilCalibrationValues, user_id: uuid.UUID
    ) -> SoilCalibrationRead:
        """Guarda la calibración que escribió una persona y recalcula las lecturas del nodo.

        Una calibración `manual` no la cambia el ajuste automático.
        """
        self._save(node_id, values.dry_adc, values.wet_adc, "manual", user_id)
        return self.calibration(node_id)

    def reset(self, node_id: uuid.UUID, now: datetime) -> SoilCalibrationRead:
        """Vuelve a la de fábrica y deja que el ajuste automático aprenda otra vez, solo con las
        lecturas que lleguen desde `now` (lo anterior pudo ser lo que la dañó)."""
        self._save(node_id, FIRMWARE_DRY_ADC, FIRMWARE_WET_ADC, "auto", None, learn_from=now)
        return self.calibration(node_id)

    def auto_calibrate(self, node_id: uuid.UUID, now: datetime) -> bool:
        """Baja el punto mojado si las lecturas de los últimos días lo piden. True si cambió.

        No toca una calibración `manual`.
        """
        current = self.calibration(node_id)
        if current.source == "manual":
            return False
        since = as_utc(now) - timedelta(days=LEARN_WINDOW_DAYS)
        row = self.session.get(SoilCalibration, node_id)
        if row is not None and row.learn_from is not None:
            since = max(since, as_utc(row.learn_from))
        query = select(TelemetryReading.soil_adc_raw).where(
            TelemetryReading.node_id == node_id,
            TelemetryReading.observed_at >= since,
            TelemetryReading.soil_adc_raw.is_not(None),
            TelemetryReading.soil_moisture_pct.is_not(None),
        )
        adcs = list(self.session.scalars(query))
        wet = learned_wet_adc(adcs, current.wet_adc, current.dry_adc)
        if wet is None:
            return False
        logger.info(
            "Sonda del nodo %s: punto mojado de %d a %d de ADC", node_id, current.wet_adc, wet
        )
        learn_from = row.learn_from if row is not None else None
        self._save(node_id, current.dry_adc, wet, "auto", None, learn_from=learn_from)
        return True

    def _save(
        self,
        node_id: uuid.UUID,
        dry: int,
        wet: int,
        source: str,
        user_id: uuid.UUID | None,
        learn_from: datetime | None = None,
    ) -> None:
        row = self.session.get(SoilCalibration, node_id)
        if row is None:
            row = SoilCalibration(node_id=node_id)
            self.session.add(row)
        row.dry_adc, row.wet_adc, row.source, row.updated_by = dry, wet, source, user_id
        row.learn_from = learn_from
        self.session.flush()
        self._recalculate(node_id, dry, wet)
        # Calibración y lecturas recalculadas van juntas: o cambian las dos o ninguna.
        self.session.commit()

    def _recalculate(self, node_id: uuid.UUID, dry: int, wet: int) -> None:
        """Recalcula en la base, en una sola sentencia, el porcentaje de las lecturas guardadas
        del nodo que traen el ADC (la misma fórmula de `calibration.soil_pct`)."""
        # En NUMERIC desde el principio: `soil_adc_raw` es SMALLINT y `(seco - adc) * 100` se
        # desbordaba en PostgreSQL, que además no tiene `round(double precision, 2)`.
        adc = cast(TelemetryReading.soil_adc_raw, Numeric)
        raw = (dry - adc) * 100 / (dry - wet)
        clamped = case((raw > 100, Decimal(100)), (raw < 0, Decimal(0)), else_=raw)
        result = self.session.execute(
            update(TelemetryReading)
            .where(
                TelemetryReading.node_id == node_id,
                TelemetryReading.soil_adc_raw.is_not(None),
                TelemetryReading.soil_moisture_pct.is_not(None),
            )
            .values(soil_moisture_pct=func.round(clamped, PCT_DECIMALS))
            .execution_options(synchronize_session=False)
        )
        logger.info("Sonda del nodo %s: %d lecturas recalculadas", node_id, result.rowcount)
