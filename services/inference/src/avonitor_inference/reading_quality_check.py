"""Revisión de la calidad de la lectura de un nodo: de la petición HTTP a los hallazgos.

Arma la serie horaria sin huecos a partir de las horas que manda el core (las que falten
quedan como no llegadas), corre `reading_quality.check_series` y devuelve lo que se cumple en
la última hora, con los datos que lo muestran para que quien revise la alerta vea en qué se
basó (ADR 0013, punto 4).
"""

import numpy as np
import pandas as pd

from avonitor_inference.reading_quality import (
    CHECKS,
    MODEL_VERSION,
    NodeSeries,
    check_series,
)
from avonitor_inference.schemas import (
    IrrigationHour,
    QualityFinding,
    ReadingQualityRequest,
    ReadingQualityResult,
)

# Las fallas de la sonda del suelo cambian lo que ve el modelo de riego; las del aire y la luz
# solo le quitan contexto.
SEVERITY = {
    "soil_stuck": "warning",
    "soil_disconnected": "warning",
    "soil_saturated": "warning",
    "soil_jump": "info",
    "light_never": "info",
    "light_at_night": "info",
    "air_sensor_missing": "info",
}


def node_series(hours: list[IrrigationHour]) -> tuple[NodeSeries, pd.DatetimeIndex]:
    """La serie del nodo en una rejilla horaria completa, desde la primera hasta la última."""
    frame = pd.DataFrame([row.model_dump() for row in hours]).set_index("hour")
    frame.index = pd.DatetimeIndex(frame.index).tz_convert("UTC")
    grid = pd.date_range(frame.index[0], frame.index[-1], freq="h")
    frame = frame.reindex(grid)
    numeric = frame[
        [
            "soil_moisture_pct",
            "soil_moisture_min_pct",
            "soil_moisture_max_pct",
            "air_temperature_c",
            "air_humidity_pct",
            "light_detected",
            "rain_mm",
        ]
    ].astype(float)
    soil = numeric["soil_moisture_pct"].to_numpy()
    series = NodeSeries(
        soil_pct=soil,
        # Una hora sin mínimo ni máximo (un core que no los manda) usa el promedio.
        soil_min_pct=numeric["soil_moisture_min_pct"]
        .fillna(numeric["soil_moisture_pct"])
        .to_numpy(),
        soil_max_pct=numeric["soil_moisture_max_pct"]
        .fillna(numeric["soil_moisture_pct"])
        .to_numpy(),
        temperature_c=numeric["air_temperature_c"].to_numpy(),
        humidity_pct=numeric["air_humidity_pct"].to_numpy(),
        light=numeric["light_detected"].to_numpy(),
        rain_mm=np.nan_to_num(numeric["rain_mm"].to_numpy(), nan=0.0),
        irrigated=frame["irrigated"].fillna(False).astype(bool).to_numpy(),
        utc_hour=grid.hour.to_numpy(),
    )
    return series, grid


def _hours_true(mask: np.ndarray) -> int:
    """Cuántas horas seguidas, hasta la última, se cumple `mask`."""
    count = 0
    for value in mask[::-1]:
        if not value:
            break
        count += 1
    return count


def _evidence(name: str, series: NodeSeries) -> dict[str, float]:
    """Los números que muestran el hallazgo en la última hora."""
    soil = series.soil_pct
    if name in ("soil_stuck", "soil_saturated", "soil_disconnected"):
        evidence = {"hours": float(_hours_true(~np.isnan(soil) & (soil == soil[-1])))}
        return evidence | {"soil_moisture_pct": float(soil[-1])}
    if name == "soil_jump":
        return {"from_pct": float(soil[-2]), "to_pct": float(soil[-1])}
    if name == "air_sensor_missing":
        silent = np.isnan(series.temperature_c) & np.isnan(series.humidity_pct)
        return {"hours": float(_hours_true(silent))}
    return {}


def check(request: ReadingQualityRequest) -> ReadingQualityResult:
    """Lo que está mal en la última hora de la serie del nodo."""
    series, grid = node_series(request.hours)
    masks = check_series(series)
    findings = [
        QualityFinding(check=name, severity=SEVERITY[name], evidence=_evidence(name, series))
        for name in CHECKS
        if masks[name][-1]
    ]
    return ReadingQualityResult(
        model_version=MODEL_VERSION, hour=grid[-1].to_pydatetime(), findings=findings
    )
