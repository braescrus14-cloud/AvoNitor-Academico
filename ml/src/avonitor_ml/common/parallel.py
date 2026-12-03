"""Presupuesto de núcleos del entrenamiento: procesos de joblib e hilos de OpenMP y BLAS.

`training.n_jobs` dice cuántos procesos usan la búsqueda de hiperparámetros, la validación
cruzada y la importancia por permutación. Eso solo no basta: joblib le da a cada proceso
`núcleos // n_jobs` hilos de OpenMP, y `HistGradientBoostingClassifier` ajustado en el proceso
principal usa todos los núcleos. `limit_cores` fija los dos para que el total quede en `n_jobs`.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager

from threadpoolctl import threadpool_limits

# Variables que joblib pasa a cada proceso hijo para acotar sus bibliotecas nativas.
WORKER_THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
# Un hilo por proceso: los procesos ya reparten los núcleos entre sí.
THREADS_PER_WORKER = 1


@contextmanager
def limit_cores(n_jobs: int) -> Iterator[None]:
    """Acota a `n_jobs` núcleos lo que se entrene dentro del bloque.

    - Proceso principal: OpenMP y BLAS con `n_jobs` hilos (`threadpoolctl`).
    - Procesos de joblib: un hilo cada uno, con las variables de `WORKER_THREAD_VARS`, que joblib
      lee al crear sus procesos.

    Al salir se restauran los hilos y las variables de entorno como estaban.
    """
    if n_jobs < 1:
        raise ValueError(f"n_jobs debe ser un número positivo de núcleos, no {n_jobs}.")
    previous = {name: os.environ.get(name) for name in WORKER_THREAD_VARS}
    os.environ.update({name: str(THREADS_PER_WORKER) for name in WORKER_THREAD_VARS})
    try:
        with threadpool_limits(limits=n_jobs):
            yield
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
