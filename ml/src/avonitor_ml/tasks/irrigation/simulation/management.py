"""Cómo riega hoy cada finca simulada, antes de que exista el modelo.

Dan la historia de riego que el modelo ve (horas desde el último riego) y crean de forma natural
suelos sobrerregados, con estrés o en su punto:

- `firmware`: la histéresis del prototipo v1.5 (`firmware/sensor-node/prototipo/`) sobre la
  lectura local del YL-100: se enclava al bajar a 30 % y solo se suelta al subir a 85 %. El
  firmware nuevo ya no decide solo (riega por órdenes de 1 h como máximo, `relay_guard`), así que
  se simula esa regla ejecutada en órdenes de una hora, con un tope de horas de bomba al día. Con
  una sonda que nunca llega a 85 % (suelo arenoso, sonda corroída) quedaría regando todo el
  día: es la línea base que el modelo debe superar.
- `calendar`: unas horas cada pocos días, llueva o no.
- `manual`: el productor riega cuando puede, sin horario fijo.
- `rainfed`: no riega.

Además la bomba se daña a veces: durante esos días no hay riego aunque se pida.
"""

from typing import Any

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.episodes import HOURS_PER_DAY, hourly_episode_mask
from avonitor_ml.tasks.irrigation.simulation.sites import Sites

DAYS_PER_WEEK = 7
DAYLIGHT_START_HOUR = 6
DAYLIGHT_END_HOUR = 18


def _calendar_mask(
    rng: np.random.Generator, count: int, n_hours: int, spec: dict[str, Any]
) -> np.ndarray:
    """Riego fijo: `hours` horas desde `start_hour`, cada `every_days` días."""
    every = rng.integers(spec["every_days"][0], spec["every_days"][1] + 1, count)[:, None]
    length = rng.integers(spec["hours"][0], spec["hours"][1] + 1, count)[:, None]
    offset = rng.integers(0, every[:, 0])[:, None]
    hours = np.arange(n_hours)[None, :]
    day = hours // HOURS_PER_DAY
    hour_of_day = hours % HOURS_PER_DAY
    on_day = (day - offset) % every == 0
    in_window = (hour_of_day >= spec["start_hour"]) & (hour_of_day < spec["start_hour"] + length)
    return on_day & in_window


def _manual_mask(
    rng: np.random.Generator, count: int, n_hours: int, spec: dict[str, Any]
) -> np.ndarray:
    """Riegos sueltos de día, unos pocos por semana."""
    days = n_hours // HOURS_PER_DAY
    per_week = rng.uniform(*spec["sessions_per_week"], count)[:, None]
    session = rng.random((count, days)) < per_week / DAYS_PER_WEEK
    mask = np.zeros((count, n_hours), dtype=bool)
    for site, day in zip(*np.nonzero(session), strict=True):
        start = day * HOURS_PER_DAY + int(rng.integers(DAYLIGHT_START_HOUR, DAYLIGHT_END_HOUR))
        length = int(rng.integers(spec["hours"][0], spec["hours"][1] + 1))
        mask[site, start : start + length] = True
    return mask


def hysteresis_step(
    latched: np.ndarray, reading_pct: np.ndarray, trigger_pct: float, stop_pct: float
) -> np.ndarray:
    """Un paso de la histéresis del v1.5: se enclava con `<= trigger` y se suelta con `>= stop`.

    El v1.5 pide tres lecturas seguidas cada 2,5 s; a escala horaria eso es la lectura de la hora.
    """
    return np.where(
        reading_pct <= trigger_pct, True, np.where(reading_pct >= stop_pct, False, latched)
    )


def hysteresis_states(readings_pct: np.ndarray, trigger_pct: float, stop_pct: float) -> np.ndarray:
    """Estado enclavado del v1.5 en cada hora de una serie `(fincas, horas)` de lecturas."""
    states = np.zeros(readings_pct.shape, dtype=bool)
    latched = np.zeros(readings_pct.shape[0], dtype=bool)
    for hour in range(readings_pct.shape[1]):
        latched = hysteresis_step(latched, readings_pct[:, hour], trigger_pct, stop_pct)
        states[:, hour] = latched
    return states


class IrrigationController:
    """Decide, hora a hora, cuántos mm riega cada finca según su forma de manejo."""

    def __init__(
        self, sites: Sites, config: dict[str, Any], rng: np.random.Generator, n_hours: int
    ) -> None:
        """Prepara los calendarios, los riegos manuales y los daños de bomba de cada finca."""
        spec = config["management"]
        count = sites.count
        self._policy = sites.management
        self._rate_mm_h = sites.irrigation_rate_mm_h
        self._firmware = spec["firmware"]
        self._hours_today = np.zeros(count, dtype=int)
        self._latched = np.zeros(count, dtype=bool)
        self._scheduled = np.where(
            (self._policy == "calendar")[:, None],
            _calendar_mask(rng, count, n_hours, spec["calendar"]),
            False,
        ) | np.where(
            (self._policy == "manual")[:, None],
            _manual_mask(rng, count, n_hours, spec["manual"]),
            False,
        )
        self.pump_failure = hourly_episode_mask(rng, count, n_hours, spec["pump_failure"])

    def decide(self, hour: int, local_soil_pct: np.ndarray) -> np.ndarray:
        """Lámina de riego (mm) de cada finca en la hora `hour`."""
        if hour % HOURS_PER_DAY == 0:
            self._hours_today[:] = 0
        firmware = self._firmware
        self._latched = hysteresis_step(
            self._latched, local_soil_pct, firmware["trigger_pct"], firmware["stop_pct"]
        )
        firmware_on = self._latched & (self._hours_today < firmware["max_hours_per_day"])
        wants_water = np.where(self._policy == "firmware", firmware_on, self._scheduled[:, hour])
        delivered = wants_water & ~self.pump_failure[:, hour]
        self._hours_today += delivered & (self._policy == "firmware")
        return np.where(delivered, self._rate_mm_h, 0.0)
