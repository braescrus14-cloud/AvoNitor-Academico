"""Lectura de la configuración de cada tarea (`ml/configs/<tarea>.yaml`)."""

from typing import Any

import yaml

from avonitor_ml.common.paths import CONFIGS_DIR


def load_task_config(task: str) -> dict[str, Any]:
    """Devuelve el YAML de la tarea como diccionario.

    Lanza `FileNotFoundError` si la tarea no tiene archivo en `ml/configs/`.
    """
    path = CONFIGS_DIR / f"{task}.yaml"
    with path.open(encoding="utf-8") as config_file:
        return yaml.safe_load(config_file)
