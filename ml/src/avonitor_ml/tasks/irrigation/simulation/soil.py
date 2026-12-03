"""Balance de agua en la zona de raíces, hora a hora (FAO-56, capítulo 8, en forma horaria).

El contenido volumétrico real `theta` (m³/m³) sube con la lluvia que logra infiltrarse, el riego,
el ascenso capilar desde el nivel freático y el encharcamiento cuando el freático sube a las
raíces. Baja con la evapotranspiración del cultivo, reducida por el coeficiente de estrés Ks
cuando el suelo se seca, y con el drenaje del agua que supera la capacidad de campo.

Estrés hídrico: el agotamiento supera el agua fácilmente aprovechable (RAW = p · TAW).
"""

from dataclasses import dataclass, fields, replace
from typing import Any

import numpy as np

from avonitor_ml.tasks.irrigation.simulation.sites import Sites

MM_PER_M = 1000.0


@dataclass(frozen=True)
class SoilParams:
    """Parámetros hidráulicos de cada finca (arreglos con un valor por finca o por muestra)."""

    theta_fc: np.ndarray
    theta_wp: np.ndarray
    theta_sat: np.ndarray
    theta_residual: np.ndarray
    root_depth_m: np.ndarray
    drainage_per_h: np.ndarray
    infiltration_mm_h: np.ndarray
    slope_runoff_fraction: np.ndarray
    kc: np.ndarray
    depletion_fraction: float
    capillary_max_mm_h: float
    capillary_decay_m: float
    flood_per_h: float

    def take(self, index: np.ndarray) -> "SoilParams":
        """Parámetros repetidos para las filas `index` (por ejemplo, una por decisión)."""
        values = {
            field.name: getattr(self, field.name)[index]
            for field in fields(self)
            if isinstance(getattr(self, field.name), np.ndarray)
        }
        return replace(self, **values)

    @property
    def total_available_mm(self) -> np.ndarray:
        """TAW: agua entre capacidad de campo y punto de marchitez en la zona de raíces."""
        return (self.theta_fc - self.theta_wp) * self.root_depth_m * MM_PER_M

    @property
    def readily_available_mm(self) -> np.ndarray:
        """RAW = p · TAW: lo que se puede gastar antes de que la planta sufra."""
        return self.depletion_fraction * self.total_available_mm


@dataclass(frozen=True)
class StepResult:
    """Estado del suelo después de una hora y los flujos de esa hora (mm)."""

    theta: np.ndarray
    actual_et_mm: np.ndarray
    drainage_mm: np.ndarray
    runoff_mm: np.ndarray


def soil_params(sites: Sites, config: dict[str, Any]) -> SoilParams:
    """Arma los parámetros del balance con las fincas y `irrigation_simulation.yaml`."""
    profile = config["sites_profile"]
    return SoilParams(
        theta_fc=sites.theta_fc,
        theta_wp=sites.theta_wp,
        theta_sat=sites.theta_sat,
        theta_residual=config["sensors"]["soil"]["residual_fraction_of_wp"] * sites.theta_wp,
        root_depth_m=sites.root_depth_m,
        drainage_per_h=sites.drainage_per_h,
        infiltration_mm_h=sites.infiltration_mm_h,
        slope_runoff_fraction=np.clip(sites.slope_pct / profile["slope_runoff_full_pct"], 0, 1),
        kc=sites.kc,
        depletion_fraction=config["label"]["depletion_fraction"],
        capillary_max_mm_h=profile["capillary_rise"]["max_mm_h"],
        capillary_decay_m=profile["capillary_rise"]["decay_m"],
        flood_per_h=profile["groundwater_flood_per_h"],
    )


def depletion_mm(theta: np.ndarray, params: SoilParams) -> np.ndarray:
    """Agotamiento de la zona de raíces respecto a capacidad de campo (0 si está más húmedo)."""
    return np.clip((params.theta_fc - theta) * params.root_depth_m * MM_PER_M, 0.0, None)


def is_stressed(theta: np.ndarray, params: SoilParams) -> np.ndarray:
    """`True` donde el agotamiento ya pasó el agua fácilmente aprovechable."""
    return depletion_mm(theta, params) > params.readily_available_mm


def is_waterlogged(theta: np.ndarray, params: SoilParams) -> np.ndarray:
    """`True` con el suelo a mitad de camino entre capacidad de campo y saturación o más."""
    return theta >= (params.theta_fc + params.theta_sat) / 2


def _stress_coefficient(depletion: np.ndarray, params: SoilParams) -> np.ndarray:
    """Ks (ecuación 84): 1 sin estrés y baja hasta 0 en el punto de marchitez."""
    total = params.total_available_mm
    readily = params.readily_available_mm
    reduced = (total - depletion) / ((1 - params.depletion_fraction) * total)
    return np.where(depletion > readily, np.clip(reduced, 0.0, 1.0), 1.0)


def step(
    theta: np.ndarray,
    rain_mm: np.ndarray,
    irrigation_mm: np.ndarray,
    et0_mm: np.ndarray,
    water_table_m: np.ndarray,
    params: SoilParams,
) -> StepResult:
    """Avanza una hora el balance de agua de todas las filas a la vez."""
    depth_mm = params.root_depth_m * MM_PER_M
    storage = theta * depth_mm
    saturated = params.theta_sat * depth_mm
    field_capacity = params.theta_fc * depth_mm

    rain_after_slope = rain_mm * (1 - params.slope_runoff_fraction)
    infiltration = np.minimum(
        np.minimum(rain_after_slope, params.infiltration_mm_h), saturated - storage
    )
    infiltration = np.clip(infiltration, 0.0, None)
    storage = storage + infiltration
    storage = storage + np.clip(np.minimum(irrigation_mm, saturated - storage), 0.0, None)

    depletion = np.clip(field_capacity - storage, 0.0, None)
    actual_et = _stress_coefficient(depletion, params) * params.kc * et0_mm
    storage = storage - actual_et

    drainage = np.where(
        storage > field_capacity, params.drainage_per_h * (storage - field_capacity), 0.0
    )
    storage = storage - drainage

    gap_m = np.clip(water_table_m - params.root_depth_m, 0.0, None)
    dryness = np.clip(depletion / params.total_available_mm, 0.0, 1.0)
    storage = storage + params.capillary_max_mm_h * np.exp(-gap_m / params.capillary_decay_m) * (
        dryness
    )
    flooded = np.clip((params.root_depth_m - water_table_m) / params.root_depth_m, 0.0, 1.0)
    storage = storage + params.flood_per_h * flooded * np.clip(saturated - storage, 0.0, None)

    storage = np.clip(storage, params.theta_residual * depth_mm, saturated)
    return StepResult(
        theta=storage / depth_mm,
        actual_et_mm=actual_et,
        drainage_mm=drainage,
        runoff_mm=rain_mm - infiltration,
    )
