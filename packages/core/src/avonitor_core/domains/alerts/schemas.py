"""Lo que entra y sale del dominio alerts."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AlertStatus = Literal["new", "seen", "resolved"]
Severity = Literal["info", "warning", "critical"]
Metric = Literal["soil_moisture_pct", "air_temperature_c", "air_humidity_pct"]
Operator = Literal["<", "<=", ">", ">="]


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    farm_id: uuid.UUID
    node_id: uuid.UUID | None
    rule_id: uuid.UUID | None
    command_id: uuid.UUID | None
    kind: str
    title: str
    description: str | None
    severity: Severity
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    displayed_at: datetime | None = None
    # Solo en `anomaly` (ADR 0013).
    check_key: str | None = None
    model_version: str | None = None
    evidence: dict[str, float] | None = None
    feedback: bool | None = None
    feedback_at: datetime | None = None


class NewAlert(BaseModel):
    """Una alerta por crear, con lo que la identifica para no repetirla."""

    farm_id: uuid.UUID
    node_id: uuid.UUID | None = None
    rule_id: uuid.UUID | None = None
    command_id: uuid.UUID | None = None
    kind: Literal["node_offline", "irrigation_failed", "threshold", "anomaly"]
    title: str
    description: str
    severity: Severity
    check_key: str | None = None
    model_version: str | None = None
    evidence: dict[str, float] | None = None


class AlertRuleCreate(BaseModel):
    """Una regla nueva: `node_id` nulo vale para toda la finca."""

    model_config = ConfigDict(extra="forbid")

    farm_id: uuid.UUID
    node_id: uuid.UUID | None = None
    name: str = Field(min_length=1, max_length=100)
    metric_key: Metric
    operator: Operator
    threshold_value: Decimal = Field(max_digits=12, decimal_places=3)
    severity: Severity


class AlertRuleUpdate(BaseModel):
    """Ajuste de una regla existente (RF-12): su umbral, su gravedad o si está activa. La
    variable y el operador no cambian: otra condición es otra regla."""

    model_config = ConfigDict(extra="forbid")

    threshold_value: Decimal | None = Field(default=None, max_digits=12, decimal_places=3)
    severity: Severity | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def _changes_something(self) -> "AlertRuleUpdate":
        if not self.model_fields_set:
            raise ValueError("Indique el umbral, la gravedad o si la regla está activa")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no puede ser nulo")
        return self


class AlertRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    farm_id: uuid.UUID
    node_id: uuid.UUID | None
    name: str
    metric_key: Metric
    operator: Operator
    threshold_value: float
    severity: Severity
    is_active: bool
    created_at: datetime
