"""Arma el dataset sintético etiquetado del riego y lo guarda en `ml/data/processed/`.

Uso: `uv run python -m avonitor_ml.tasks.irrigation.dataset`
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from avonitor_ml.common.config import load_task_config
from avonitor_ml.common.paths import DATA_DIR
from avonitor_ml.tasks.irrigation.labeling import RULE_COLUMN, TARGET
from avonitor_ml.tasks.irrigation.synthetic import VARIETY_COLUMN, generate_dataset

logger = logging.getLogger(__name__)

DATASET_VERSION = "v1"
OUTPUT_DIR = DATA_DIR / "processed" / "irrigation"


def class_balance(dataset: pd.DataFrame, balance_range: tuple[float, float]) -> dict[str, Any]:
    """Cuenta cada clase y cada regla, y dice si la clase 1 está dentro del rango aceptable."""
    positive_share = float(dataset[TARGET].mean())
    low, high = balance_range
    return {
        "rows": len(dataset),
        "class_counts": {str(k): int(v) for k, v in dataset[TARGET].value_counts().items()},
        "positive_share": round(positive_share, 4),
        "balance_range": [low, high],
        "is_balanced": low <= positive_share <= high,
        "rule_counts": {str(k): int(v) for k, v in dataset[RULE_COLUMN].value_counts().items()},
    }


def build(temperature_sensor: str, rows: int, seed: int, output_dir: Path) -> dict[str, Any]:
    """Genera el dataset, lo guarda en CSV con su resumen JSON y devuelve el resumen."""
    config = load_task_config("irrigation")
    dataset = generate_dataset(rows, temperature_sensor, config, seed)
    summary = {
        "dataset_version": DATASET_VERSION,
        "temperature_sensor": temperature_sensor,
        "seed": seed,
        "features": config["features"],
        "variety_counts": {
            str(k): int(v) for k, v in dataset[VARIETY_COLUMN].value_counts().items()
        },
        **class_balance(dataset, tuple(config["synthetic"]["balance_range"])),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"synthetic-{DATASET_VERSION}"
    dataset.to_csv(output_dir / f"{stem}.csv", index=False)
    (output_dir / f"{stem}.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def main() -> None:
    """Lee los argumentos de la línea de comandos y arma el dataset."""
    config = load_task_config("irrigation")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sensor", default=config["labeling"]["default_temperature_sensor"])
    parser.add_argument("--rows", type=int, default=config["synthetic"]["rows"])
    parser.add_argument("--seed", type=int, default=config["random_state"])
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    summary = build(args.sensor, args.rows, args.seed, args.output_dir)
    logger.info(json.dumps(summary, indent=2, ensure_ascii=False))
    if not summary["is_balanced"]:
        logger.warning(
            "La clase 1 queda fuera de %s: revisar `synthetic`", summary["balance_range"]
        )


if __name__ == "__main__":
    main()
