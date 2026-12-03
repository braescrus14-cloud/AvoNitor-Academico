import copy

import pytest

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.parallel import limit_cores
from avonitor_ml.tasks.irrigation.simulated_dataset import build_dataset

# Núcleos de las pruebas: el flujo en paralelo se prueba igual con dos y la máquina sigue libre.
TEST_N_JOBS = 2


@pytest.fixture(scope="session", autouse=True)
def few_cores():
    """Acota a `TEST_N_JOBS` los procesos de joblib y los hilos de OpenMP de estas pruebas.

    Sin esto `HistGradientBoostingClassifier` usa todos los núcleos de la máquina aunque
    `training.n_jobs` sea 2.
    """
    with limit_cores(TEST_N_JOBS):
        yield


@pytest.fixture(scope="session")
def configs():
    """Simulador chico con clima sintético (90 días) y un entrenamiento reducido."""
    simulation = copy.deepcopy(load_task_config("irrigation_simulation"))
    simulation |= {"climate_source": "synthetic", "days": 90}
    irrigation = copy.deepcopy(load_task_config("irrigation"))
    # Dos pliegues y dos candidatos con un solo valor: la prueba mide el flujo, no el modelo.
    irrigation["training"] |= {
        "cv_folds": 2,
        "n_jobs": TEST_N_JOBS,
        "candidates": {
            "decision_tree": {"max_depth": [4]},
            "gradient_boosting": {"learning_rate": [0.1], "max_leaf_nodes": [15]},
        },
    }
    return simulation, irrigation


@pytest.fixture(scope="session")
def dataset_rows() -> int:
    """Decisiones del dataset chico de las pruebas."""
    return 3000


@pytest.fixture(scope="session")
def dataset(configs, dataset_rows):
    """Dataset v2 de 3000 decisiones de 10 fincas, con semilla fija."""
    simulation, irrigation = configs
    frame, _ = build_dataset(simulation, irrigation, seed=5, rows=dataset_rows, sites=10)
    return frame
