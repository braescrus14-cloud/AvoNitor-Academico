from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from avonitor_core.domains.devices.service import NodeNotFoundError
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.irrigation import dataset
from avonitor_core.domains.irrigation.models import IrrigationCommandEvent
from avonitor_core.domains.irrigation.schemas import CommandCreate, IrrigationHour
from avonitor_core.domains.irrigation.service import InvalidRangeError, IrrigationService
from avonitor_core.domains.telemetry.schemas import HourlyReading, TelemetryReadingCreate
from avonitor_core.domains.telemetry.service import TelemetryService
from avonitor_core.domains.weather.schemas import ForecastWindow, ObservedHour
from avonitor_core.domains.weather.service import FORECAST_MAX_AGE, WeatherService
from avonitor_core.integrations.weather import WeatherHour

HOUR = timedelta(hours=1)
H = datetime(2026, 11, 19, 14, 0, tzinfo=UTC)


def reading(hour: datetime, soil: float | None) -> HourlyReading:
    return HourlyReading(
        hour=hour,
        readings=0 if soil is None else 3,
        soil_moisture_pct=soil,
        air_temperature_c=None if soil is None else 18.25,
        air_humidity_pct=None,
        light_detected=None if soil is None else 2 / 3,
    )


def window(issued_at: datetime) -> ForecastWindow:
    return ForecastWindow(
        issued_at=issued_at, precipitation_mm=6.5, precipitation_probability_pct=80, hours=24
    )


def test_rows_join_sensors_weather_and_irrigation_without_rounding():
    rows = dataset.build_rows(
        readings=[reading(H - HOUR, 41.26), reading(H, None)],
        observations=[ObservedHour(hour=H - HOUR, precipitation_mm=1.2, et0_mm=0.3)],
        forecasts={H - HOUR: window(H - HOUR), H: window(H - HOUR - FORECAST_MAX_AGE)},
        irrigation=[IrrigationHour(hour=H - HOUR, irrigated=True, irrigated_s=600)],
    )
    first, second = rows
    assert (first.readings, first.soil_moisture_pct, first.light_detected) == (
        3,
        41.26,
        pytest.approx(2 / 3),
    )
    assert (first.precipitation_mm, first.et0_mm) == (1.2, 0.3)
    assert (first.forecast_precipitation_24h_mm, first.precipitation_probability_pct) == (6.5, 80)
    assert not first.weather_missing
    assert (first.irrigated, first.irrigated_s) == (True, 600)
    # Una hora sin lecturas es una fila con vacíos, nunca ceros; el pronóstico de más de
    # `FORECAST_MAX_AGE` no cuenta, igual que en la inferencia.
    assert (second.readings, second.soil_moisture_pct, second.precipitation_mm) == (0, None, None)
    assert second.forecast_precipitation_24h_mm is None and second.weather_missing
    assert (second.irrigated, second.irrigated_s) == (False, 0)


def test_columns_follow_the_row_fields():
    assert set(dataset.DATASET_COLUMNS) == set(dataset.DatasetRow.model_fields)


@pytest.fixture
def node_with_data(session, node):
    """`nodo-01` con lecturas a las 13:00 y 14:00, clima consultado a las 13:05 y un riego de
    10 min a las 12:10."""
    telemetry = TelemetryService(session)
    for seq, minutes in enumerate((-60, -30, 0)):
        moment = H + timedelta(minutes=minutes)
        telemetry.record_reading(
            TelemetryReadingCreate(
                node_id=node.id,
                observed_at=moment,
                received_at=moment,
                seq=seq,
                schema_version="telemetry.v2",
                soil_moisture_pct=Decimal("35.0") + seq,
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


def test_the_dataset_has_one_row_per_hour_from_every_domain(session, node_with_data):
    rows = IrrigationService(session).dataset(node_with_data.id, H - 3 * HOUR, H)
    assert [row.hour for row in rows] == [H - step * HOUR for step in (3, 2, 1, 0)]
    by_hour = {row.hour: row for row in rows}
    assert (by_hour[H - HOUR].readings, by_hour[H - HOUR].soil_moisture_pct) == (1, 35.0)
    assert (by_hour[H].readings, by_hour[H].soil_moisture_pct) == (2, 36.5)
    assert by_hour[H - HOUR].precipitation_mm == 0.5 and by_hour[H].precipitation_mm is None
    assert [row.irrigated_s for row in rows] == [0, 600, 0, 0]
    # El pronóstico se emitió a las 13:05: antes de esa hora no había ninguno.
    assert [row.weather_missing for row in rows] == [True, True, True, False]
    assert by_hour[H].forecast_precipitation_24h_mm == 12.0


@pytest.mark.parametrize(
    ("first", "last"),
    [
        (H - HOUR, H - 2 * HOUR),
        (H + timedelta(minutes=30), H + 2 * HOUR),
        (H - timedelta(days=31), H),
    ],
)
def test_the_range_must_be_whole_forward_hours_up_to_a_month(session, node, first, last):
    with pytest.raises(InvalidRangeError):
        IrrigationService(session).dataset(node.id, first, last)


def test_a_full_month_fits(session, node):
    first = H - timedelta(days=31) + HOUR
    assert len(IrrigationService(session).dataset(node.id, first, H)) == 31 * 24


def test_the_dataset_of_an_unknown_node_is_refused(session, node):
    with pytest.raises(NodeNotFoundError):
        IrrigationService(session).dataset(node.plot_id, H - HOUR, H)
