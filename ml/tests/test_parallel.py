import os

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_info

from avonitor_ml.common.parallel import WORKER_THREAD_VARS, limit_cores


def openmp_threads() -> list[int]:
    return [pool["num_threads"] for pool in threadpool_info() if pool["user_api"] == "openmp"]


def test_limit_cores_bounds_threads_and_restores_them(monkeypatch):
    monkeypatch.setenv("OMP_NUM_THREADS", "4")
    monkeypatch.delenv("MKL_NUM_THREADS", raising=False)
    features, target = np.arange(40.0).reshape(-1, 1), np.arange(40) % 2
    HistGradientBoostingClassifier(max_iter=2).fit(features, target)  # carga el OpenMP
    before = openmp_threads()
    with limit_cores(2):
        assert openmp_threads() and all(threads <= 2 for threads in openmp_threads())
        assert all(os.environ[name] == "1" for name in WORKER_THREAD_VARS)
    assert openmp_threads() == before
    assert os.environ["OMP_NUM_THREADS"] == "4"
    assert "MKL_NUM_THREADS" not in os.environ
