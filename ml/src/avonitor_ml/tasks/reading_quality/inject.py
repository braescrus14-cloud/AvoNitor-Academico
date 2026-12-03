"""La serie de cada finca simulada con sus fallas, y la verdad de cada falla hora por hora.

Las fallas de la sonda y del DHT ya las simula el escenario de riego (`SensorFaults`). Las que
no simula se inyectan aquí sobre la serie que vería el core, con otra semilla, para no tocar el
dataset del modelo de riego: lectura saturada, saltos, LDR que no ve la luz o que la ve de
noche.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

from avonitor_inference.reading_quality import CHECKS
from avonitor_ml.tasks.irrigation.hourly_features import HourlyInputs
from avonitor_ml.tasks.irrigation.simulation.episodes import hourly_episode_mask
from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation

# Lo que se inyecta nunca cae en 0 ni en 100 % exactos: esos son otras fallas.
JUMP_FLOOR_PCT, JUMP_CEILING_PCT = 1.0, 99.0


@dataclass(frozen=True)
class FaultySeries:
    """Arreglos `(fincas, horas)` como los vería el core, y la verdad de cada revisión."""

    soil_pct: np.ndarray
    temperature_c: np.ndarray
    humidity_pct: np.ndarray
    light: np.ndarray
    rain_mm: np.ndarray
    irrigated: np.ndarray
    utc_hour: np.ndarray
    truth: dict[str, np.ndarray]


def _shifted(mask: np.ndarray, hours: int) -> np.ndarray:
    """`mask` corrido `hours` horas hacia adelante en el eje del tiempo."""
    out = np.zeros_like(mask)
    out[:, hours:] = mask[:, :-hours] if hours else mask
    return out


def _spread(mask: np.ndarray, hours: int) -> np.ndarray:
    """Horas de `mask` y las `hours` siguientes."""
    out = mask.copy()
    for step in range(1, hours + 1):
        out |= _shifted(mask, step)
    return out


def build(simulation: Simulation, inputs: HourlyInputs, spec: dict[str, Any], seed: int):
    """Inyecta las fallas de `spec` (sección `inject` del YAML) y arma la verdad."""
    rng = np.random.default_rng(seed)
    soil = inputs.soil_moisture_pct.copy()
    light = inputs.light_detected.copy()
    faults = simulation.faults
    online = ~faults.node_offline
    n_sites, n_hours = soil.shape
    truth = {name: np.zeros((n_sites, n_hours), dtype=bool) for name in CHECKS}
    truth["soil_stuck"] = faults.soil_stuck & online
    truth["soil_disconnected"] = faults.soil_disconnected & online
    truth["air_sensor_missing"] = faults.dht_dropout & online
    # Horas sanas: ninguna falla simulada ni el nodo caído. Lo inyectado cae solo en ellas.
    free = online & ~faults.soil_stuck & ~faults.soil_disconnected & ~faults.dht_dropout
    free &= ~np.isnan(soil)

    def episodes(name: str) -> np.ndarray:
        nonlocal free
        mask = hourly_episode_mask(rng, n_sites, n_hours, spec[name]) & free
        free &= ~mask
        return mask

    saturated = episodes("soil_saturated")
    soil[saturated] = 100.0
    truth["soil_saturated"] = saturated

    spike_spec = spec["soil_jump"]
    spikes = (rng.random((n_sites, n_hours)) < spike_spec["rate_per_year"] / (365 * 24)) & free
    sizes = rng.uniform(*spike_spec["size_pct"], (n_sites, n_hours))
    signs = np.where(rng.random((n_sites, n_hours)) < 0.5, -1.0, 1.0)
    soil = np.where(spikes, np.clip(soil + signs * sizes, JUMP_FLOOR_PCT, JUMP_CEILING_PCT), soil)
    # El salto se ve en la hora del pico y en la siguiente, cuando la lectura vuelve.
    truth["soil_jump"] = _spread(spikes, 1)
    free &= ~truth["soil_jump"]

    never = episodes("light_never") & ~np.isnan(light)
    light[never] = 0.0
    truth["light_never"] = never
    at_night = episodes("light_at_night") & ~np.isnan(light)
    light[at_night] = 1.0
    truth["light_at_night"] = at_night

    local = np.asarray(inputs.timestamps).astype("datetime64[h]").astype(np.int64) % 24
    utc_hour = (local + 5) % 24
    return FaultySeries(
        soil_pct=soil,
        temperature_c=inputs.air_temperature_c,
        humidity_pct=inputs.air_humidity_pct,
        light=light,
        rain_mm=np.nan_to_num(inputs.rain_mm, nan=0.0),
        irrigated=inputs.irrigated.astype(bool),
        utc_hour=utc_hour,
        truth=truth,
    )
