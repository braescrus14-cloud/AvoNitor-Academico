"""Reglas de alerta con las que arranca una finca (RF-12), tomadas de `agronomia/umbrales.md`.

Todas son [PROVISIONAL]: los umbrales del sensor de suelo no tienen fuente y se calibran en
cada finca, y los de temperatura y humedad del aire cambian por variedad. Una finca puede
tener lotes de variedades distintas, así que se usa el valor conservador de cada variable.
Cada finca las ajusta después en su propia tabla `alert_rules`.
"""

from decimal import Decimal
from typing import NamedTuple

from .schemas import Metric, Operator, Severity


class DefaultRule(NamedTuple):
    name: str
    metric_key: Metric
    operator: Operator
    threshold_value: Decimal
    severity: Severity


DEFAULT_RULES = (
    # §2.1: con `soil_moisture_pct` ≤ 45 % se etiqueta «regar».
    DefaultRule("Suelo seco", "soil_moisture_pct", "<=", Decimal("45"), "warning"),
    # §2.1: con ≥ 90 % se bloquea el riego por saturación.
    DefaultRule("Suelo saturado", "soil_moisture_pct", ">=", Decimal("90"), "warning"),
    # §2.2: bloqueo por frío de Lorena y Criollo (≤ 4,0 °C). En Hass es la banda de alerta
    # de frío nocturno (4-10 °C), así que avisa antes de su helada (≤ 2,0 °C).
    DefaultRule("Riesgo de helada", "air_temperature_c", "<=", Decimal("4"), "critical"),
    # §2.2: en Hass, crítico desde 30-32 °C (cierre estomático y caída de fruto joven).
    DefaultRule("Calor", "air_temperature_c", ">=", Decimal("30"), "warning"),
    # §2.3: en Hass, desecación con humedad relativa < 50 %. Lorena y Criollo no tienen cifra.
    DefaultRule("Aire muy seco", "air_humidity_pct", "<", Decimal("50"), "warning"),
)
