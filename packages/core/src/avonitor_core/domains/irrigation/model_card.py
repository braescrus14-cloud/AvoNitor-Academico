"""Ficha del modelo de riego vigente (`GET /analysis/model`). Funciones puras: no leen la base."""

from datetime import datetime, timedelta

from avonitor_core.utc import as_utc

from .schemas import AiModelRead, ModelCardRead

# Cada cuánto corre `avonitor-recommend` (`infra/README.md` y el servicio
# `irrigation-recommend` de `infra/compose.yaml`). Si se cambia allá, se cambia aquí.
SCHEDULE = timedelta(minutes=30)
# Metas de validación del proyecto: RNF-01 (exactitud ≥ 80 %) y RNF-02 (F1 ≥ 0,80).
VALIDATION_TARGETS = {"accuracy": 0.80, "f1": 0.80}


def next_run_at(last_run_at: datetime | None, now: datetime) -> datetime | None:
    """Cuándo debería correr el próximo análisis programado: 30 min después del último.

    `None` si nunca corrió o si ya debió correr y no lo hizo (el programador está parado):
    la web oculta la cuenta regresiva en vez de mostrar una hora que no se va a cumplir.
    """
    if last_run_at is None:
        return None
    upcoming = as_utc(last_run_at) + SCHEDULE
    return upcoming if upcoming > as_utc(now) else None


def model_card(model: AiModelRead, last_run_at: datetime | None, now: datetime) -> ModelCardRead:
    """La ficha con las métricas que publicó `ml/`, las metas y la próxima ejecución."""
    return ModelCardRead(
        model_version=model.version,
        algorithm=model.algorithm,
        trained_at=model.trained_at,
        features=model.features,
        metrics=model.metrics or {},
        targets=VALIDATION_TARGETS,
        schedule_minutes=int(SCHEDULE.total_seconds() // 60),
        next_run_at=next_run_at(last_run_at, now),
    )
