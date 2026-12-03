"""Fincas simuladas: lo que hace distinta a cada una y que el modelo **no** ve directamente.

El suelo, la distancia al agua, el nivel freático, la pendiente, los camellones, la edad de los
árboles, el caudal del goteo y la forma de regar cambian cuánto dura el agua en el suelo. El
modelo solo recibe las lecturas del nodo y el clima; tiene que inferir esto de cómo se mueven.
"""

from dataclasses import dataclass, fields
from typing import Any

import numpy as np
import pandas as pd

METERS_PER_HUNDRED = 100.0


@dataclass(frozen=True)
class Sites:
    """Atributos fijos de cada finca: un arreglo de numpy por atributo, un valor por finca."""

    site_id: np.ndarray
    location: np.ndarray
    variety: np.ndarray
    altitude_m: np.ndarray
    soil_texture: np.ndarray
    theta_fc: np.ndarray
    theta_wp: np.ndarray
    theta_sat: np.ndarray
    drainage_per_h: np.ndarray
    infiltration_mm_h: np.ndarray
    root_depth_m: np.ndarray
    water_distance_m: np.ndarray
    water_table_base_m: np.ndarray
    slope_pct: np.ndarray
    raised_beds: np.ndarray
    tree_age_years: np.ndarray
    kc: np.ndarray
    irrigation_rate_mm_h: np.ndarray
    management: np.ndarray

    @property
    def count(self) -> int:
        """Número de fincas."""
        return len(self.site_id)

    def to_frame(self) -> pd.DataFrame:
        """Una fila por finca, para revisar el dataset."""
        return pd.DataFrame({field.name: getattr(self, field.name) for field in fields(self)})


def _weighted_choice(rng: np.random.Generator, weights: dict[str, float], size: int) -> np.ndarray:
    """Sortea `size` claves de `weights` con probabilidad proporcional a su peso."""
    names = list(weights)
    shares = np.array([weights[name] for name in names], dtype=float)
    return rng.choice(names, size=size, p=shares / shares.sum())


def _uniform_by_key(
    rng: np.random.Generator, keys: np.ndarray, ranges: dict[str, list[float]]
) -> np.ndarray:
    """Sortea un valor uniforme por fila dentro del rango de su clave."""
    low = np.array([ranges[key][0] for key in keys], dtype=float)
    high = np.array([ranges[key][1] for key in keys], dtype=float)
    return rng.uniform(low, high)


def _water_distance(rng: np.random.Generator, spec: dict[str, Any], size: int) -> np.ndarray:
    """Distancia al cuerpo de agua más cercano, por clase (ribereña, media o lejana)."""
    classes = _weighted_choice(rng, {name: value["share"] for name, value in spec.items()}, size)
    return _uniform_by_key(rng, classes, {name: value["range"] for name, value in spec.items()})


def _soil_property(textures: np.ndarray, soils: dict[str, Any], name: str) -> np.ndarray:
    """Propiedad hidráulica `name` del suelo de cada finca."""
    return np.array([soils[texture][name] for texture in textures], dtype=float)


def _water_table_base(
    rng: np.random.Generator, distance_m: np.ndarray, spec: dict[str, Any]
) -> np.ndarray:
    """Profundidad del nivel freático en tiempo normal: más hondo lejos del agua."""
    depth = (
        spec["base_m"]
        + spec["m_per_100m"] * distance_m / METERS_PER_HUNDRED
        + rng.normal(0.0, spec["sd_m"], distance_m.size)
    )
    return np.clip(depth, spec["floor_m"], spec["max_m"])


def _crop_coefficient(age_years: np.ndarray, spec: dict[str, float]) -> np.ndarray:
    """Kc que sube de árbol joven a adulto (FAO-56, cuadro 12)."""
    maturity = np.clip(age_years / spec["years_to_mature"], 0.0, 1.0)
    return spec["young"] + (spec["mature"] - spec["young"]) * maturity


def _place_in_locations(
    rng: np.random.Generator, variety: np.ndarray, real_climate: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    """Ubica cada finca en un municipio donde se da su variedad, a una altitud cercana."""
    locations = real_climate["locations"]
    names, altitudes = [], []
    for name in variety:
        options = [location for location in locations if name in location["varieties"]]
        chosen = options[int(rng.integers(len(options)))]
        names.append(chosen["name"])
        altitudes.append(chosen["altitude_m"])
    altitude = np.array(altitudes, dtype=float) + rng.normal(
        0.0, real_climate["site_altitude_sd_m"], variety.size
    )
    return np.array(names), altitude


def sample_sites(count: int, config: dict[str, Any], rng: np.random.Generator) -> Sites:
    """Sortea `count` fincas con la sección `sites_profile` de `irrigation_simulation.yaml`.

    Con `climate_source: open_meteo`, cada finca queda en un municipio real de su variedad; con
    `synthetic`, la altitud sale del rango de la variedad.
    """
    profile = config["sites_profile"]
    variety = _weighted_choice(rng, profile["variety_weights"], count)
    if config["climate_source"] == "open_meteo":
        location, altitude = _place_in_locations(rng, variety, config["real_climate"])
    else:
        location = np.full(count, "sintetica")
        altitude = _uniform_by_key(rng, variety, profile["altitude_m"])
    texture = np.array(
        [_weighted_choice(rng, profile["soil_weights"][name], 1)[0] for name in variety]
    )
    soils = profile["soils"]
    distance = _water_distance(rng, profile["water_distance_m"], count)
    raised_beds = rng.random(count) < profile["raised_beds_share"]
    drainage = _soil_property(texture, soils, "drainage_per_h") * np.where(
        raised_beds, profile["raised_bed_drainage_factor"], 1.0
    )
    age = rng.uniform(*profile["tree_age_years"], count)
    return Sites(
        site_id=np.array([f"finca-{index:03d}" for index in range(count)]),
        location=location,
        variety=variety,
        altitude_m=altitude,
        soil_texture=texture,
        theta_fc=_soil_property(texture, soils, "theta_fc"),
        theta_wp=_soil_property(texture, soils, "theta_wp"),
        theta_sat=_soil_property(texture, soils, "theta_sat"),
        drainage_per_h=np.clip(drainage, 0.0, 1.0),
        infiltration_mm_h=_soil_property(texture, soils, "infiltration_mm_h"),
        root_depth_m=rng.uniform(*profile["root_depth_m"], count),
        water_distance_m=distance,
        water_table_base_m=_water_table_base(rng, distance, profile["water_table"]),
        slope_pct=rng.uniform(*profile["slope_pct"], count),
        raised_beds=raised_beds,
        tree_age_years=age,
        kc=_crop_coefficient(age, profile["kc"]),
        irrigation_rate_mm_h=rng.uniform(*profile["irrigation_rate_mm_h"], count),
        management=_weighted_choice(rng, profile["management_weights"], count),
    )
