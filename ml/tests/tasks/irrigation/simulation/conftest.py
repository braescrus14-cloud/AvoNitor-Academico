import copy

import pytest

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.simulation.scenario import Simulation, run_simulation

SMALL_SITES = 6
SMALL_DAYS = 60


@pytest.fixture(scope="session")
def irrigation_config() -> dict:
    return load_task_config("irrigation")


@pytest.fixture
def small_config() -> dict:
    """Configuración del simulador con clima sintético y pocas fincas (sin red ni descargas)."""
    config = copy.deepcopy(load_task_config("irrigation_simulation"))
    config["climate_source"] = "synthetic"
    config["sites"] = SMALL_SITES
    config["days"] = SMALL_DAYS
    return config


@pytest.fixture(scope="session")
def small_simulation() -> Simulation:
    config = copy.deepcopy(load_task_config("irrigation_simulation"))
    config["climate_source"] = "synthetic"
    config["days"] = SMALL_DAYS
    return run_simulation(config, seed=3, sites_count=SMALL_SITES)
