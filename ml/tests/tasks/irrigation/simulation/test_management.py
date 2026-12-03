from dataclasses import replace

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.management import (
    IrrigationController,
    hysteresis_states,
)
from avonitor_ml.tasks.irrigation.simulation.sites import sample_sites

HOURS = 72


def controller(config: dict, policy: str) -> IrrigationController:
    rng = np.random.default_rng(0)
    sites = sample_sites(3, config, rng)
    sites = replace(sites, management=np.full(3, policy))
    control = IrrigationController(sites, config, rng, HOURS)
    control.pump_failure[:] = False
    return control


def test_v15_hysteresis_latches_until_the_stop_reading():
    # Como el prototipo v1.5: se enclava con 30 % o menos y solo se suelta con 85 % o más.
    readings = np.array([[50.0, 30.0, 40.0, 84.0, 85.0, 60.0]])
    np.testing.assert_array_equal(
        hysteresis_states(readings, 30.0, 85.0), [[False, True, True, True, False, False]]
    )


def test_firmware_starts_at_its_trigger_and_keeps_watering(small_config):
    control = controller(small_config, "firmware")
    trigger = small_config["management"]["firmware"]["trigger_pct"]
    water = control.decide(0, np.array([trigger, trigger + 0.1, 80.0]))
    assert water[0] > 0
    assert water[1] == 0 and water[2] == 0
    assert control.decide(1, np.array([60.0, 60.0, 60.0]))[0] > 0  # sigue enclavado


def test_firmware_respects_the_daily_pump_limit(small_config):
    control = controller(small_config, "firmware")
    limit = small_config["management"]["firmware"]["max_hours_per_day"]
    dry = np.zeros(3)
    hours_on = sum(int(control.decide(hour, dry)[0] > 0) for hour in range(24))
    assert hours_on == limit
    assert control.decide(24, dry)[0] > 0  # al día siguiente vuelve a regar


def test_broken_pump_delivers_no_water(small_config):
    control = controller(small_config, "firmware")
    control.pump_failure[:, 5] = True
    assert (control.decide(5, np.zeros(3)) == 0).all()


def test_rainfed_farms_never_irrigate(small_config):
    control = controller(small_config, "rainfed")
    assert all((control.decide(hour, np.zeros(3)) == 0).all() for hour in range(HOURS))
