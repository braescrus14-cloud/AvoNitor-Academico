"""Tareas programadas: franjas del reloj y una sola copia a la vez."""

import os
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine

from avonitor_core.scheduling import exclusive, slot_start

POSTGRES_URL = os.environ.get("AVONITOR_TEST_POSTGRES_URL")


def test_a_moment_falls_in_the_slot_that_contains_it():
    now = datetime(2026, 11, 21, 10, 47, 12, tzinfo=UTC)
    assert slot_start(now, timedelta(minutes=30)) == datetime(2026, 11, 21, 10, 30, tzinfo=UTC)
    assert slot_start(now, timedelta(hours=1)) == datetime(2026, 11, 21, 10, tzinfo=UTC)


def test_two_seconds_apart_across_the_hour_are_different_slots():
    before = datetime(2026, 11, 21, 10, 59, 59, tzinfo=UTC)
    after = before + timedelta(seconds=2)
    every = timedelta(hours=1)
    assert slot_start(before, every) != slot_start(after, every)


def test_slots_are_counted_in_utc():
    bogota = timezone(timedelta(hours=-5))
    now = datetime(2026, 11, 21, 5, 47, tzinfo=bogota)
    assert slot_start(now, timedelta(minutes=30)) == datetime(2026, 11, 21, 10, 30, tzinfo=UTC)


def test_sqlite_always_takes_the_job():
    with exclusive(create_engine("sqlite://"), "job") as taken:
        assert taken is True


@pytest.mark.skipif(not POSTGRES_URL, reason="Sin AVONITOR_TEST_POSTGRES_URL no hay PostgreSQL")
def test_only_one_copy_takes_the_job_at_a_time():
    first, second = create_engine(POSTGRES_URL), create_engine(POSTGRES_URL)
    try:
        with exclusive(first, "avonitor-test-job") as taken:
            assert taken is True
            with exclusive(second, "avonitor-test-job") as also_taken:
                assert also_taken is False
            with exclusive(second, "avonitor-test-other-job") as other:
                assert other is True
        with exclusive(second, "avonitor-test-job") as taken_after:
            assert taken_after is True
    finally:
        first.dispose()
        second.dispose()
