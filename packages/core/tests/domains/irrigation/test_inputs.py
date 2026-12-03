from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.service import NodeNotFoundError
from avonitor_core.domains.farms.schemas import CropCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation import inputs
from avonitor_core.domains.irrigation.models import IrrigationCommandEvent
from avonitor_core.domains.irrigation.schemas import CommandCreate, IrrigationHour
from avonitor_core.domains.irrigation.service import IrrigationService
from avonitor_core.domains.telemetry.schemas import HourlyReading, TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.domains.weather.schemas import ForecastWindow, ObservedHour
from avonitor_core.domains.weather.service import FORECAST_MAX_AGE, WeatherService
from avonitor_core.integrations.weather import WeatherHour

HOUR = timedelta(hours=1)
H = datetime(2026, 11, 19, 14, 0, tzinfo=UTC)
NOW = H + timedelta(minutes=20)


def forecast(issued_at: datetime) -> ForecastWindow:
    return ForecastWindow(
        issued_at=issued_at,
        precipitation_mm=6.5,
        precipitation_probability_pct=80,
        hours=24,
    )


def reading(hour: datetime, soil: float | None) -> HourlyReading:
    return HourlyReading(
        hour=hour,
        readings=0 if soil is None else 3,
        soil_moisture_pct=soil,
        air_temperature_c=None if soil is None else 18.25,
        air_humidity_pct=None,
        light_detected=None if soil is None else 2 / 3,
    )


def test_decision_hour_and_its_721_hours():
    assert inputs.decision_hour(NOW) == H
    assert inputs.decision_hour(H) == H
    hours = inputs.history_hours(H)
    assert (len(hours), hours[0], hours[-1]) == (721, H - 720 * HOUR, H)


@pytest.mark.parametrize(
    ("raw", "key"), [("Hass", "hass"), (" Booth 8 ", "booth_8"), ("", None), (None, None)]
)
def test_variety_key_follows_the_ml_catalog(raw, key):
    assert inputs.variety_key(raw) == key


def test_rows_join_sensors_weather_and_irrigation_by_hour():
    rows = inputs.build_hours(
        H,
        readings=[reading(H - HOUR, 41.26), reading(H, 39.94)],
        observations=[ObservedHour(hour=H - HOUR, precipitation_mm=1.2, et0_mm=0.3)],
        forecast=forecast(H - HOUR),
        irrigation=[IrrigationHour(hour=H - HOUR, irrigated=True, irrigated_s=600)],
    )
    before, last = rows[-2], rows[-1]
    assert (before.soil_moisture_pct, last.soil_moisture_pct) == (41.3, 39.9)
    assert (last.air_temperature_c, last.light_detected) == (18.25, pytest.approx(2 / 3))
    assert (before.rain_mm, before.et0_mm, before.weather_missing) == (1.2, 0.3, False)
    assert before.irrigated and not last.irrigated
    # El pronóstico va solo en la última fila.
    assert (before.forecast_24h_mm, before.precipitation_probability_pct) == (None, None)
    assert (last.forecast_24h_mm, last.precipitation_probability_pct) == (6.5, 80)
    assert not last.weather_missing
    # Las horas sin nada son filas con `None`, no huecos.
    gap = rows[0]
    assert (gap.soil_moisture_pct, gap.rain_mm, gap.weather_missing, gap.irrigated) == (
        None,
        None,
        True,
        False,
    )


@pytest.mark.parametrize(
    ("issued_at", "current"),
    [
        (H - FORECAST_MAX_AGE, True),
        (H - FORECAST_MAX_AGE - timedelta(seconds=1), False),
        (None, False),
    ],
)
def test_only_a_recent_forecast_counts_at_the_decision_hour(issued_at, current):
    window = None if issued_at is None else forecast(issued_at)
    last = inputs.build_hours(H, [], [], window, [])[-1]
    assert last.weather_missing is not current
    assert last.precipitation_probability_pct == (80 if current else None)


@pytest.fixture
def node_with_history(session, node, monkeypatch):
    """`nodo-01` con Hass, lecturas en las dos últimas horas, clima y un riego a las 12:10."""
    FarmService(session).add_crop(node.plot_id, CropCreate(variety="Hass"))
    telemetry = TelemetryService(session)
    for seq, minutes in enumerate((-90, -30, 0)):
        moment = H + timedelta(minutes=minutes)
        telemetry.record_reading(
            TelemetryReadingCreate(
                node_id=node.id,
                observed_at=moment,
                received_at=moment,
                seq=seq,
                schema_version="telemetry.v2",
                soil_moisture_pct=Decimal("35.0") + seq,
                light_detected=True,
            )
        )
    hours = [
        WeatherHour(ends_at=H + step * HOUR, precipitation_mm=0.5, et0_mm=0.1)
        for step in range(-3, 30)
    ]
    WeatherService(session, lambda *_args, **_kw: hours).refresh(
        FarmService(session).get_farm("finca-uts"), H - HOUR + timedelta(minutes=5)
    )
    service = IrrigationService(session)
    began = H - 2 * HOUR + timedelta(minutes=10)
    command = service.create_command(
        CommandCreate(node_id=node.id, action="start", duration_s=600, origin="schedule"), began
    )
    session.add(
        IrrigationCommandEvent(command_id=command.command_id, status="accepted", received_at=began)
    )
    session.commit()
    return node


def test_the_node_series_comes_from_every_domain(session, node_with_history):
    series = IrrigationService(session).hourly_inputs(node_with_history.id, NOW)
    assert (series.decision_hour, series.variety, len(series.hours)) == (H, "hass", 721)
    assert series.readings_last_hour == 2
    assert series.forecast_issued_at == H - HOUR + timedelta(minutes=5)
    by_hour = {row.hour: row for row in series.hours}
    assert by_hour[H - HOUR].soil_moisture_pct == 35.0
    assert by_hour[H].soil_moisture_pct == 36.5
    assert by_hour[H].light_detected == 1.0
    assert by_hour[H - HOUR].rain_mm == 0.5 and by_hour[H].rain_mm is None
    assert [h for h, row in by_hour.items() if row.irrigated] == [H - 2 * HOUR]
    assert series.last.forecast_24h_mm == 12.0 and not series.last.weather_missing


def test_the_series_of_an_unknown_node_is_refused(session, node):
    with pytest.raises(NodeNotFoundError):
        IrrigationService(session).hourly_inputs(node.plot_id, NOW)
