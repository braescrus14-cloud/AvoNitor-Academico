"""Agrega `feature_config` al `metadata.json` de un modelo exportado antes de que existiera.

Uso: `uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.complete_metadata
ml/models/irrigation/irrigation-0.2.0`

`train.export_model` ya guarda el bloque al exportar; este comando es para `irrigation-0.2.0`,
que se exportó sin él y no se reentrena. Toma el bloque de `irrigation.yaml` actual, así que solo
sirve si el catálogo de variedades no cambió desde el entrenamiento: se comprueba que las
features sean las del modelo y nunca se reemplaza un bloque que ya exista.
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Any

from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.hourly_features import feature_config
from avonitor_ml.tasks.irrigation.train import write_metadata

logger = logging.getLogger(__name__)


def complete_metadata(version_dir: Path, irrigation_config: dict[str, Any]) -> bool:
    """Agrega `feature_config` a `version_dir/metadata.json`; `False` si ya lo tenía igual.

    Lanza `ValueError` si las features del modelo no son las de la configuración o si el
    `metadata.json` ya trae un `feature_config` distinto.
    """
    path = version_dir / "metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    block = feature_config(irrigation_config)
    configured = [*block["features"], *block["temporal_features"]]
    if metadata.get("features") != configured:
        raise ValueError(
            f"Las features de {path} no son las de irrigation.yaml: la configuración cambió "
            "desde el entrenamiento y no sirve para completar este modelo."
        )
    current = metadata.get("feature_config")
    if current == block:
        return False
    if current is not None:
        raise ValueError(f"{path} ya tiene un feature_config distinto; no se reemplaza.")
    metadata["feature_config"] = block
    write_metadata(path, metadata)
    return True


def main() -> None:
    """Completa el `metadata.json` de la carpeta del modelo que se pase."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version_dir", type=Path, help="ml/models/irrigation/<versión>")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    written = complete_metadata(args.version_dir, load_task_config("irrigation"))
    logger.info(
        "%s: %s",
        args.version_dir / "metadata.json",
        "feature_config agregado" if written else "ya tenía este feature_config",
    )


if __name__ == "__main__":
    main()
