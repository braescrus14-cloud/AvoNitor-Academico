from datetime import UTC, datetime, timedelta, timezone

from avonitor_core.utc import as_utc

COLOMBIA = timezone(timedelta(hours=-5))


def test_naive_time_is_taken_as_utc():
    assert as_utc(datetime(2026, 11, 19, 12, 0)) == datetime(2026, 11, 19, 12, 0, tzinfo=UTC)


def test_other_zone_is_converted_to_utc():
    moment = as_utc(datetime(2026, 11, 19, 7, 0, tzinfo=COLOMBIA))
    assert moment.tzinfo is UTC and moment.hour == 12
