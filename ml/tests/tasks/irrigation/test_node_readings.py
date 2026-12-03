import csv
import json
from datetime import UTC, datetime

import pytest

from avonitor_ml.tasks.irrigation.node_readings import (
    READING_COLUMNS,
    Reading,
    ReadingStore,
    Site,
    parse_header,
    parse_reading,
)

NOW = datetime(2026, 11, 20, 15, 30, tzinfo=UTC)


def _rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_parse_reading_reads_every_column():
    assert parse_reading("R,7,123456,2245,75.3,28.4,74.4,0\r\n") == Reading(
        7, 123456, 2245, 75.3, 28.4, 74.4, False
    )


def test_failed_sensor_is_none_not_zero():
    reading = parse_reading("R,8,183456,2245,75.3,,,1")
    assert reading.air_temperature_c is None
    assert reading.air_humidity_pct is None
    assert reading.light_detected is True


def test_out_of_range_value_is_discarded_like_the_system():
    # telemetry.v2: el aire va de -20 a 60 °C; 85 °C es un DHT22 dañado, no una medida.
    reading = parse_reading("R,9,1,2245,75.3,85.0,74.4,0")
    assert reading.air_temperature_c is None
    assert reading.air_humidity_pct == 74.4


@pytest.mark.parametrize(
    "line",
    [
        "AVONITOR v1.5 - INICIADO",
        "R,1,2,3",
        "R,1,2,2245,75.3,28.4,74.4,2",
        "R,x,2,2245,75.3,28.4,74.4,0",
        "R,1,2,22@5,75.3,28.4,74.4,0",
        "X,1,2,2245,75.3,28.4,74.4,0",
    ],
)
def test_malformed_lines_are_not_readings(line):
    assert parse_reading(line) is None


def test_parse_header_reads_key_value_pairs():
    header = parse_header("# avonitor-collector firmware=0.1.0 format=1 interval_s=60")
    assert header == {"firmware": "0.1.0", "format": "1", "interval_s": "60"}
    assert parse_header("R,1,2,3") == {}


def test_store_writes_one_csv_per_utc_day_with_header(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    store.add_reading(parse_reading("R,0,2500,2245,75.3,28.4,74.4,0"), NOW)
    store.add_reading(parse_reading("R,1,62500,2246,75.2,,,1"), NOW)

    path = tmp_path / "nodo-lab-01" / "readings-2026-11-20.csv"
    rows = _rows(path)
    assert list(rows[0]) == list(READING_COLUMNS)
    assert rows[0]["received_at"] == "2026-11-20T15:30:00+00:00"
    assert rows[1]["air_temperature_c"] == ""
    assert rows[1]["light_detected"] == "1"
    assert store.saved == 2


def test_seq_going_back_starts_a_new_session(tmp_path):
    # El ESP32 se reinició (se desenchufó o se cargó de nuevo): seq vuelve a 0.
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    for line in ("R,0,2500,2245,75.3,28.4,74.4,0", "R,1,62500,2245,75.3,28.4,74.4,0"):
        store.add_reading(parse_reading(line), NOW)
    store.add_reading(parse_reading("R,0,2500,2245,75.3,28.4,74.4,0"), NOW)

    sessions = [row["session"] for row in _rows(store.folder / "readings-2026-11-20.csv")]
    assert sessions == ["1", "1", "2"]


def test_header_goes_to_the_manifest_with_the_site(tmp_path):
    site = Site("nodo-lab-01", place="Maceta 1", latitude=7.06, longitude=-73.1, variety="hass")
    store = ReadingStore(site, root=tmp_path)
    store.add_header({"firmware": "0.1.0", "format": "1", "soil_adc_dry": "4095"}, NOW)

    manifest = json.loads((store.folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["place"] == "Maceta 1"
    assert manifest["variety"] == "hass"
    assert manifest["sessions"][0]["firmware"]["soil_adc_dry"] == "4095"


def test_unsupported_format_is_refused(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    with pytest.raises(ValueError, match="Formato"):
        store.add_header({"format": "2"}, NOW)


def test_new_run_keeps_previous_site_and_sessions(tmp_path):
    first = ReadingStore(Site("nodo-lab-01", place="Maceta 1"), root=tmp_path)
    first.add_reading(parse_reading("R,0,2500,2245,75.3,28.4,74.4,0"), NOW)

    second = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    second.add_reading(parse_reading("R,0,2500,2245,75.3,28.4,74.4,0"), NOW)

    manifest = json.loads((second.folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["place"] == "Maceta 1"
    assert len(manifest["sessions"]) == 2


def test_event_note_is_saved_with_time(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    store.add_event("Riego a mano: 500 ml", NOW)
    rows = _rows(store.folder / "events.csv")
    assert rows == [
        {
            "received_at": "2026-11-20T15:30:00+00:00",
            "node_id": "nodo-lab-01",
            "note": "Riego a mano: 500 ml",
        }
    ]
