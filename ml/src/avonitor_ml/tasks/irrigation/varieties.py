"""Rasgos de cada variedad de aguacate para el modelo: composición por raza y umbral de frío.

El modelo no recibe el nombre de la variedad, sino su composición racial (antillana,
guatemalteca, mexicana) y su umbral de frío. Así una variedad nueva (Choquette, Booth 8 u otra
que registre el productor en `crops.variety`) se usa con solo agregarla al catálogo `varieties`
de `irrigation.yaml`, sin reentrenar. Una variedad que no esté en el catálogo se trata como la más
sensible al frío (`unknown_variety`), para que el bloqueo por helada actúe antes del daño.
"""

from typing import Any

import pandas as pd

RACES = ("antillana", "guatemalteca", "mexicana")


def normalize(name: str) -> str:
    """Nombre de la variedad como clave del catálogo: minúsculas, sin espacios ni guiones."""
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def races_of(name: str, config: dict[str, Any]) -> dict[str, float]:
    """Composición por raza de la variedad (suma 1); la de `unknown_variety` si no se conoce."""
    catalog = config["varieties"]
    shares = catalog.get(normalize(name), config["unknown_variety"])
    total = sum(shares.values())
    return {race: shares.get(race, 0.0) / total for race in RACES}


def cold_block_c(name: str, config: dict[str, Any]) -> float:
    """Umbral de frío de la variedad (°C), sin el margen del sensor.

    Usa el valor propio de `labeling.cold_block_temp_c` si existe; si no, el más alto (el más
    conservador) de las razas que la componen.
    """
    own = config["labeling"]["cold_block_temp_c"].get(normalize(name))
    if own is not None:
        return float(own)
    by_race = config["race_cold_block_temp_c"]
    return max(by_race[race] for race, share in races_of(name, config).items() if share > 0)


def variety_traits(names: list[str] | pd.Series, config: dict[str, Any]) -> pd.DataFrame:
    """Una fila por variedad con `race_<raza>_share` y `variety_cold_block_c` (features)."""
    rows = []
    for name in names:
        shares = races_of(name, config)
        rows.append(
            {
                **{f"race_{race}_share": shares[race] for race in RACES},
                "variety_cold_block_c": cold_block_c(name, config),
            }
        )
    return pd.DataFrame(rows)
