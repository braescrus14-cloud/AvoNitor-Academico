"""Episodios aleatorios en el tiempo: sequías, olas de calor, fallas de sensores, apagones.

Todos siguen el mismo modelo: los inicios llegan como un proceso de Poisson (una tasa por año)
y cada episodio dura un número entero de pasos sorteado en un rango.
"""

import numpy as np

DAYS_PER_YEAR = 365.25
HOURS_PER_DAY = 24


def episode_mask(
    rng: np.random.Generator,
    n_sites: int,
    n_steps: int,
    rate_per_year: float,
    length_steps: tuple[int, int],
    steps_per_year: float,
    start_weight: np.ndarray | None = None,
) -> np.ndarray:
    """Devuelve una máscara booleana `(n_sites, n_steps)` con los episodios activos.

    `start_weight` (`n_steps`,) multiplica la tasa de inicio en cada paso; sirve, por ejemplo,
    para que las sequías empiecen más en años de El Niño. Los episodios pueden solaparse.
    """
    mask = np.zeros((n_sites, n_steps), dtype=bool)
    if rate_per_year <= 0:
        return mask
    weight = np.ones(n_steps) if start_weight is None else np.asarray(start_weight, dtype=float)
    start_probability = np.clip(rate_per_year / steps_per_year * weight, 0.0, 1.0)
    starts = rng.random((n_sites, n_steps)) < start_probability
    low, high = length_steps
    for site, step in zip(*np.nonzero(starts), strict=True):
        length = int(rng.integers(low, high + 1))
        mask[site, step : step + length] = True
    return mask


def hourly_episode_mask(
    rng: np.random.Generator, n_sites: int, n_hours: int, spec: dict
) -> np.ndarray:
    """Atajo para episodios por hora a partir de `{rate_per_year, hours: [min, max]}`."""
    low, high = spec["hours"]
    return episode_mask(
        rng,
        n_sites,
        n_hours,
        spec["rate_per_year"],
        (int(low), int(high)),
        DAYS_PER_YEAR * HOURS_PER_DAY,
    )


def daily_to_hourly(daily: np.ndarray) -> np.ndarray:
    """Repite cada día 24 veces en el último eje: `(…, días)` → `(…, horas)`."""
    return np.repeat(daily, HOURS_PER_DAY, axis=-1)
