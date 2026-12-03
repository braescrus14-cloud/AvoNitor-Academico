"""Contrato HTTP de la inferencia: la serie horaria de un nodo entra; sale la recomendación de
riego o la revisión de la calidad de sus lecturas.

La semántica de cada columna es la de `HourlyInputs` (`docs/ml/modelos.md`, sección 7.1); aquí solo
se valida la forma y los rangos. Los errores de validación se responden sin el valor recibido
(`main.py`).
"""

from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

# Filas por petición: 721 h (30 días y una hora) bastan para las features; el resto es margen.
MAX_HOURS = 2000
HOUR = timedelta(hours=1)


class IrrigationHour(BaseModel):
    """Una hora de la serie del nodo. `null` es un dato que no llegó."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    hour: AwareDatetime = Field(description="Hora en punto en UTC (con `Z` u offset).")
    soil_moisture_pct: float | None = Field(ge=0, le=100)
    soil_moisture_min_pct: float | None = Field(
        default=None, ge=0, le=100, description="Lectura más baja del suelo en la hora."
    )
    soil_moisture_max_pct: float | None = Field(
        default=None, ge=0, le=100, description="Lectura más alta del suelo en la hora."
    )
    air_temperature_c: float | None
    air_humidity_pct: float | None = Field(ge=0, le=100)
    light_detected: float | None = Field(
        ge=0, le=1, description="Fracción de las lecturas de la hora que detectaron luz."
    )
    rain_mm: float | None = Field(ge=0)
    et0_mm: float | None = Field(ge=0)
    forecast_24h_mm: float | None = Field(ge=0)
    precipitation_probability_pct: float | None = Field(ge=0, le=100)
    weather_missing: bool
    irrigated: bool

    @field_validator("hour")
    @classmethod
    def _on_the_hour_utc(cls, value: datetime) -> datetime:
        """Pasa la hora a UTC y exige que sea en punto."""
        utc = value.astimezone(UTC)
        if utc.minute or utc.second or utc.microsecond:
            raise ValueError("Debe ser una hora en punto en UTC (HH:00:00).")
        return utc


class IrrigationPredictRequest(BaseModel):
    """Serie horaria de UN nodo, en orden ascendente; la última fila es la hora que se decide."""

    model_config = ConfigDict(extra="forbid")

    variety: str | None = Field(
        default=None,
        max_length=64,
        description="`crops.variety`; `null` o una desconocida usa `unknown_variety`.",
    )
    hours: list[IrrigationHour] = Field(min_length=1, max_length=MAX_HOURS)

    @model_validator(mode="after")
    def _ascending_and_bounded(self) -> "IrrigationPredictRequest":
        """Horas sin repetir, en orden, y que rellenadas no pasen de `MAX_HOURS` filas."""
        stamps = [row.hour for row in self.hours]
        if any(later <= earlier for earlier, later in pairwise(stamps)):
            raise ValueError("Las horas deben ir en orden ascendente y sin repetirse.")
        if stamps[-1] - stamps[0] >= MAX_HOURS * HOUR:
            raise ValueError(f"La serie no puede abarcar más de {MAX_HOURS} horas.")
        return self


class IrrigationPrediction(BaseModel):
    """Recomendación del modelo para la última hora de la serie."""

    model_version: str
    irrigation_recommended: bool = Field(description="`probability >= threshold`.")
    probability: float
    threshold: float
    features: dict[str, float | None] = Field(
        description="Las features del modelo, en el orden de `metadata.features`; `null` = NaN."
    )


class ReadingQualityRequest(BaseModel):
    """Serie horaria de UN nodo, en orden ascendente, la misma del modelo de riego; se revisa su
    última hora. Con 72 h alcanza: la revisión más larga (la luz) mira 48 h."""

    model_config = ConfigDict(extra="forbid")

    hours: list[IrrigationHour] = Field(min_length=1, max_length=MAX_HOURS)

    @model_validator(mode="after")
    def _ascending_and_bounded(self) -> "ReadingQualityRequest":
        """Horas sin repetir, en orden, y que rellenadas no pasen de `MAX_HOURS` filas."""
        stamps = [row.hour for row in self.hours]
        if any(later <= earlier for earlier, later in pairwise(stamps)):
            raise ValueError("Las horas deben ir en orden ascendente y sin repetirse.")
        if stamps[-1] - stamps[0] >= MAX_HOURS * HOUR:
            raise ValueError(f"La serie no puede abarcar más de {MAX_HOURS} horas.")
        return self


class QualityFinding(BaseModel):
    """Una revisión que se cumple en la última hora, con los datos que la muestran."""

    check: Literal[
        "soil_stuck",
        "soil_disconnected",
        "soil_saturated",
        "soil_jump",
        "light_never",
        "light_at_night",
        "air_sensor_missing",
    ]
    severity: Literal["info", "warning"]
    evidence: dict[str, float] = Field(
        description="Horas seguidas (`hours`), lectura (`soil_moisture_pct`) o el salto "
        "(`from_pct`, `to_pct`), según la revisión."
    )


class ReadingQualityResult(BaseModel):
    """Lo que el detector `quality` encontró en la última hora de la serie."""

    model_version: str
    hour: datetime = Field(description="La hora revisada, en UTC.")
    findings: list[QualityFinding]
