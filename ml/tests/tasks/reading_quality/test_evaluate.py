"""El detector `quality` de la inferencia, medido sobre la simulación de `reading_quality.yaml`.

Si alguien cambia un umbral de `services/inference/.../reading_quality.py` y la detección
empeora o aparecen falsas alarmas, esta prueba falla antes de que llegue a producción.
"""

import numpy as np
import pytest

from avonitor_inference.reading_quality import CHECKS
from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.reading_quality.evaluate import evaluate, markdown, runs, score

# La de `reading_quality.yaml` (40 nodos × 365 días) corre en un segundo: con una más chica cada
# falla ocurre pocas veces y un solo episodio perdido mueve mucho la cifra.
MIN_RECALL = 0.85


@pytest.fixture(scope="module")
def config() -> dict:
    return load_task_config("reading_quality")


@pytest.fixture(scope="module")
def scores(config):
    return evaluate(config, load_task_config("irrigation_simulation"))


def test_every_check_is_measured(scores):
    assert [item.name for item in scores] == list(CHECKS)


def test_every_fault_that_happens_is_mostly_detected(scores):
    happened = {item.name: item.recall for item in scores if item.episodes}
    assert len(happened) == len(CHECKS)
    assert {name: recall for name, recall in happened.items() if recall < MIN_RECALL} == {}


def test_no_check_raises_false_alarms_over_the_limit(scores, config):
    limit = config["max_false_alarms_per_node_day"]
    assert [item.name for item in scores if item.false_alarms_per_node_day > limit] == []


def test_the_report_marks_a_check_over_the_limit(scores, config):
    table = markdown(scores, config | {"max_false_alarms_per_node_day": -1.0})
    assert table.count("⚠️") == len(CHECKS)


def test_runs_finds_each_stretch_with_its_last_hour():
    assert runs(np.array([True, True, False, True, False, False, True])) == [(0, 1), (3, 3), (6, 6)]


def test_a_detection_far_from_any_fault_is_a_false_alarm_and_near_another_a_confusion():
    truth = np.zeros((1, 40), dtype=bool)
    other = np.zeros((1, 40), dtype=bool)
    found = np.zeros((1, 40), dtype=bool)
    truth[0, 5:8] = True
    found[0, 9] = True  # dentro de la tolerancia: detecta el episodio
    other[0, 20:22] = True
    found[0, 21] = True  # durante otra falla: confusión
    found[0, 35] = True  # sin ninguna falla cerca: falsa alarma
    result = score("soil_stuck", found, truth, truth | other, tolerance_h=3)
    assert (result.episodes, result.detected, result.median_delay_h) == (1, 1, 4.0)
    assert (result.false_alarms, result.confusions) == (1, 1)
