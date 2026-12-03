from datetime import UTC, datetime, timedelta

import pytest

from avonitor_core.domains.telemetry.history import (
    FIVE_MINUTES_UP_TO,
    HOURLY_UP_TO,
    MAX_HISTORY_RANGE,
    InvalidRangeError,
    aggregate,
    bucket_start,
    choose_interval,
)

T0 = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)


@pytest.mark.parametrize(
    ("length", "interval"),
    [
        (timedelta(0), "5m"),
        (FIVE_MINUTES_UP_TO, "5m"),
        (FIVE_MINUTES_UP_TO + timedelta(seconds=1), "1h"),
        (HOURLY_UP_TO, "1h"),
        (HOURLY_UP_TO + timedelta(seconds=1), "1d"),
    ],
)
def test_interval_depends_on_the_range(length, interval):
    assert choose_interval(T0, T0 + length) == interval


def test_range_up_to_ninety_days_is_allowed_and_longer_is_not():
    assert choose_interval(T0, T0 + MAX_HISTORY_RANGE) == "1d"
    with pytest.raises(InvalidRangeError, match="90 días"):
        choose_interval(T0, T0 + MAX_HISTORY_RANGE + timedelta(seconds=1))


def test_inverted_range_is_rejected():
    with pytest.raises(InvalidRangeError, match="posterior"):
        choose_interval(T0, T0 - timedelta(seconds=1))


def test_daily_bucket_starts_at_utc_midnight():
    moment = datetime(2026, 11, 18, 23, 59, tzinfo=UTC)
    assert bucket_start(moment, timedelta(days=1)) == datetime(2026, 11, 18, tzinfo=UTC)
    assert bucket_start(moment, HOUR) == datetime(2026, 11, 18, 23, tzinfo=UTC)


def test_aggregate_per_hour_skips_hours_without_readings():
    values = [
        (T0, 40.0),
        (T0 + timedelta(minutes=30), 38.0),
        (T0 + timedelta(hours=2, minutes=5), 35.5),
    ]
    points, summary = aggregate(values, HOUR)
    assert [(p.ts, p.avg, p.min, p.max) for p in points] == [
        (T0, 39.0, 38.0, 40.0),
        (T0 + 2 * HOUR, 35.5, 35.5, 35.5),
    ]
    assert (summary.avg, summary.min, summary.max) == (37.83, 35.5, 40.0)


def test_light_average_is_the_fraction_with_light():
    values = [(T0, 1.0), (T0 + timedelta(minutes=1), 0.0), (T0 + timedelta(minutes=2), 1.0)]
    [point], _ = aggregate(values, HOUR)
    assert (point.avg, point.min, point.max) == (0.67, 0.0, 1.0)


def test_empty_range_has_no_points_and_empty_summary():
    points, summary = aggregate([], HOUR)
    assert points == [] and (summary.avg, summary.min, summary.max) == (None, None, None)


def test_a_short_range_keeps_five_minute_detail():
    # Con puntos horarios, la última hora de un nodo quedaba en uno o dos puntos.
    values = [(T0 + timedelta(minutes=minute), float(minute)) for minute in range(0, 60, 1)]
    points, _ = aggregate(values, timedelta(minutes=5))
    assert len(points) == 12
    assert (points[0].min, points[0].max) == (0.0, 4.0)
