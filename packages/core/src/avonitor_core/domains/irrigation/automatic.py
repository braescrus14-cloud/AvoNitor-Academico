"""Riego automático (CU-08, RF-15, RF-16): cuándo una recomendación se vuelve una orden.

El modelo recomienda; esta regla decide con los ajustes del nodo y las salvaguardas
(`docs/ml/etiquetado.md` §6, «Disparo por nodo»). Funciones puras: no leen la base.
"""

from datetime import datetime, timedelta

from avonitor_core.utc import as_utc

from .quality import soil_fault
from .schemas import NodeSettingsRead, RecommendationRead

# Cuánto riega una orden automática [PROVISIONAL]: no hay fuente agronómica de cuánto regar
# (los litros por árbol de la ficha no tienen fuente, `etiquetado.md` §7). Nunca pasa del
# `max_duration_s` del nodo. La recomendación se repite cada 30 min: si el suelo sigue seco,
# el siguiente análisis vuelve a regar.
AUTOMATIC_DURATION_S = 600
# `requisitos.md` §5: un nodo con más de 10 min sin datos no arranca el riego automático.
MAX_READING_AGE = timedelta(minutes=10)


def automatic_duration(
    recommendation: RecommendationRead,
    settings: NodeSettingsRead,
    last_reading_at: datetime | None,
    now: datetime,
) -> tuple[int | None, str]:
    """Segundos que debe regar el nodo y por qué; `None` si no se riega solo.

    Riega si el modo automático está encendido, la sonda del suelo no está en falla según la
    revisión de calidad (ADR 0013), el modelo consultado recomienda regar, el nodo mandó datos
    hace menos de 10 min y la humedad del suelo del análisis está por debajo del disparo del
    nodo (RF-20). La lluvia ya la descontó la recomendación (DEC-004). Que el nodo esté en línea
    y no esté regando lo revisa `request_command`.
    """
    if not settings.automatic_mode:
        return None, "el modo automático está apagado"
    # Con la sonda pegada en un valor seco, el automático regaría una y otra vez. El detector
    # solo puede frenar el riego, nunca arrancarlo: el manual sigue disponible.
    fault = soil_fault(recommendation.quality)
    if fault is not None:
        return None, f"la sonda del suelo parece en falla ({fault}); se revisa antes de regar solo"
    if recommendation.model_id is None or not recommendation.irrigation_recommended:
        return None, "el modelo no recomienda regar"
    if last_reading_at is None or as_utc(now) - as_utc(last_reading_at) > MAX_READING_AGE:
        return None, "el nodo lleva más de 10 min sin enviar datos"
    soil_pct = recommendation.inputs.get("soil_moisture_pct")
    if soil_pct is None:
        return None, "el análisis no tiene la humedad del suelo"
    if soil_pct >= settings.soil_moisture_trigger_pct:
        return None, (
            f"el suelo está en {soil_pct:.1f} %, no por debajo del disparo del nodo "
            f"({settings.soil_moisture_trigger_pct:.1f} %)"
        )
    duration_s = min(AUTOMATIC_DURATION_S, settings.max_duration_s)
    return duration_s, f"suelo en {soil_pct:.1f} % y el modelo recomienda regar"
