"""Latido del ingestor que mira el HEALTHCHECK de la imagen."""

import asyncio
import contextlib

from avonitor_ingestor.health import beat, is_alive


def test_without_a_beat_it_is_not_alive(tmp_path):
    assert is_alive(tmp_path / "alive") is False


def test_a_recent_beat_is_alive_and_an_old_one_is_not(tmp_path):
    path = tmp_path / "alive"
    path.touch()
    written = path.stat().st_mtime
    assert is_alive(path, max_age_s=30, now=written + 29) is True
    assert is_alive(path, max_age_s=30, now=written + 31) is False


def test_beat_writes_the_file_while_it_runs(tmp_path):
    path = tmp_path / "alive"

    async def run_briefly() -> None:
        task = asyncio.create_task(beat(path, every_s=0.01))
        await asyncio.sleep(0.05)
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    asyncio.run(run_briefly())
    assert is_alive(path) is True
