from datetime import UTC, date, datetime

from avonitor_core.domains.water import levels


def test_the_available_water_never_goes_below_zero():
    # El pozo se recarga y el riego se estima: lo regado puede pasar lo medido.
    assert levels.available_l(1000, 250) == 750
    assert levels.available_l(100, 250) == 0


def test_the_percentage_needs_a_known_capacity_and_stays_within_100():
    assert levels.available_pct(750, 1000) == 75.0
    assert levels.available_pct(750, None) is None
    assert levels.available_pct(1200, 1000) == 100.0


def test_a_late_night_irrigation_counts_for_the_farm_day_not_the_utc_day():
    # 02:00 UTC del 23 son las 21:00 del 22 en Colombia.
    assert levels.local_day(datetime(2026, 11, 23, 2, 0, tzinfo=UTC)) == date(2026, 11, 22)
    assert levels.day_start(date(2026, 11, 22)) == datetime(2026, 11, 22, 5, 0, tzinfo=UTC)


def test_liters_by_day_fills_days_without_irrigation_and_ignores_other_days():
    days = [date(2026, 11, 21), date(2026, 11, 22)]
    rows = [
        (datetime(2026, 11, 22, 12, 0, tzinfo=UTC), 30.0),
        (datetime(2026, 11, 23, 2, 0, tzinfo=UTC), 12.5),
        (datetime(2026, 11, 20, 12, 0, tzinfo=UTC), 99.0),
    ]
    assert levels.liters_by_day(rows, days) == [0.0, 42.5]
