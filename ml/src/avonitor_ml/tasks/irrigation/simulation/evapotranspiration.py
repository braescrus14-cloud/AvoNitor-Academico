"""Radiación solar y evapotranspiración de referencia horaria (FAO-56, Allen et al., 1998).

Con estas funciones el clima simulado mueve el agua del suelo igual que en campo: el calor, el
aire seco, el sol y el viento secan más rápido, y la humedad del aire y la luz que mide el nodo
pasan a importar para el riego.
"""

import numpy as np

SOLAR_CONSTANT_MJ_M2_MIN = 0.0820  # Gsc, ecuación 21
MINUTES_PER_DAY = 24 * 60
DAYS_PER_YEAR = 365
STEFAN_BOLTZMANN_MJ_K4_M2_H = 2.043e-10  # σ por hora, ecuación 53
KELVIN_OFFSET = 273.16
NET_SHORTWAVE_FRACTION = 0.77  # 1 - albedo de 0,23 del cultivo de referencia
SUNRISE_HOUR = 6  # cerca del ecuador el día dura ~12 h todo el año
SUNSET_HOUR = 18
SOIL_HEAT_DAY = 0.1  # G = 0,1·Rn de día y 0,5·Rn de noche (ecuaciones 45-46)
SOIL_HEAT_NIGHT = 0.5
MJ_M2_H_TO_W_M2 = 1e6 / 3600


def saturation_vapor_pressure_kpa(temperature_c: np.ndarray) -> np.ndarray:
    """Presión de vapor de saturación (ecuación 11)."""
    return 0.6108 * np.exp(17.27 * temperature_c / (temperature_c + 237.3))


def extraterrestrial_radiation_mj_m2_day(
    day_of_year: np.ndarray, latitude_deg: float
) -> np.ndarray:
    """Radiación extraterrestre diaria Ra (ecuaciones 21 a 25)."""
    latitude = np.deg2rad(latitude_deg)
    angle = 2 * np.pi * day_of_year / DAYS_PER_YEAR
    inverse_distance = 1 + 0.033 * np.cos(angle)
    declination = 0.409 * np.sin(angle - 1.39)
    sunset_angle = np.arccos(-np.tan(latitude) * np.tan(declination))
    return (
        MINUTES_PER_DAY
        / np.pi
        * SOLAR_CONSTANT_MJ_M2_MIN
        * inverse_distance
        * (
            sunset_angle * np.sin(latitude) * np.sin(declination)
            + np.cos(latitude) * np.cos(declination) * np.sin(sunset_angle)
        )
    )


def daylight_profile() -> np.ndarray:
    """Fracción de la radiación del día que cae en cada una de las 24 horas (suma 1)."""
    hours = np.arange(24) + 0.5
    shape = np.where(
        (hours > SUNRISE_HOUR) & (hours < SUNSET_HOUR),
        np.sin(np.pi * (hours - SUNRISE_HOUR) / (SUNSET_HOUR - SUNRISE_HOUR)),
        0.0,
    )
    return shape / shape.sum()


def atmospheric_pressure_kpa(altitude_m: np.ndarray) -> np.ndarray:
    """Presión atmosférica según la altitud (ecuación 7)."""
    return 101.3 * ((293 - 0.0065 * altitude_m) / 293) ** 5.26


def reference_et_mm_h(
    temperature_c: np.ndarray,
    actual_vapor_pressure_kpa: np.ndarray,
    shortwave_mj_m2_h: np.ndarray,
    clear_sky_ratio: np.ndarray,
    wind_ms: np.ndarray,
    altitude_m: np.ndarray,
) -> np.ndarray:
    """ET0 horaria de Penman-Monteith (ecuación 53), en mm por hora.

    `clear_sky_ratio` es Rs/Rso del día (0,3 a 1); con él se estima la radiación de onda larga
    también de noche. `altitude_m` debe poder difundirse contra la temperatura.
    """
    saturation = saturation_vapor_pressure_kpa(temperature_c)
    slope = 4098 * saturation / (temperature_c + 237.3) ** 2
    psychrometric = 0.665e-3 * atmospheric_pressure_kpa(altitude_m)
    longwave = (
        STEFAN_BOLTZMANN_MJ_K4_M2_H
        * (temperature_c + KELVIN_OFFSET) ** 4
        * (0.34 - 0.14 * np.sqrt(np.clip(actual_vapor_pressure_kpa, 0.0, None)))
        * (1.35 * clear_sky_ratio - 0.35)
    )
    net_radiation = NET_SHORTWAVE_FRACTION * shortwave_mj_m2_h - longwave
    soil_heat = np.where(shortwave_mj_m2_h > 0, SOIL_HEAT_DAY, SOIL_HEAT_NIGHT) * net_radiation
    deficit = np.clip(saturation - actual_vapor_pressure_kpa, 0.0, None)
    numerator = (
        0.408 * slope * (net_radiation - soil_heat)
        + psychrometric * (37 / (temperature_c + 273)) * wind_ms * deficit
    )
    denominator = slope + psychrometric * (1 + 0.34 * wind_ms)
    return np.clip(numerator / denominator, 0.0, None)


def vapor_pressure_deficit_kpa(temperature_c: np.ndarray, humidity_pct: np.ndarray) -> np.ndarray:
    """Déficit de presión de vapor a partir de la temperatura y la humedad relativa."""
    saturation = saturation_vapor_pressure_kpa(temperature_c)
    return saturation * (1 - np.clip(humidity_pct, 0.0, 100.0) / 100.0)
