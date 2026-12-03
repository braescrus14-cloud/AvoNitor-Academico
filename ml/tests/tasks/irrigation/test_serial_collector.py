import csv
from datetime import UTC, datetime

from avonitor_ml.tasks.irrigation import serial_collector
from avonitor_ml.tasks.irrigation.node_readings import ReadingStore, Site

NOW = datetime(2026, 11, 20, 15, 30, tzinfo=UTC)

# Lo que sale por el puerto al enchufar el nodo: el arranque del ESP32, la cabecera y lecturas.
BOOT_OUTPUT = [
    "ets Jul 29 2019 12:21:46\r\n",
    "rst:0x1 (POWERON_RESET),boot:0x17 (SPI_FAST_FLASH_BOOT)\r\n",
    "\r\n",
    "# avonitor-collector firmware=0.1.0 format=1 interval_s=60\r\n",
    "R,0,2500,2245,75.3,28.4,74.4,0\r\n",
    "R,1,62500,22",
    "R,2,122500,2263,74.6,28.4,74.4,0\r\n",
]


def test_record_lines_keeps_only_readings_and_headers(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    serial_collector.record_lines(BOOT_OUTPUT, store, clock=lambda: NOW)

    with (store.folder / "readings-2026-11-20.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    # La línea cortada (seq 1) no entra: es mejor perderla que guardar columnas corridas.
    assert [row["seq"] for row in rows] == ["0", "2"]
    assert store.site.sessions[0]["firmware"]["interval_s"] == "60"


def test_node_restart_keeps_the_calibration_in_the_new_session(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    header = "# soil_sensor=yl100 soil_adc_dry=4095 soil_adc_wet=1639\r\n"
    reading = "R,0,2500,2245,75.3,28.4,74.4,0\r\n"
    serial_collector.record_lines([header, reading, header, reading], store, clock=lambda: NOW)

    sessions = store.site.sessions
    assert len(sessions) == 2
    assert sessions[1]["firmware"]["soil_adc_wet"] == "1639"


def test_new_calibration_opens_its_own_session(tmp_path):
    store = ReadingStore(Site("nodo-lab-01"), root=tmp_path)
    lines = [
        "# soil_adc_wet=1639\r\n",
        "R,0,2500,2245,75.3,28.4,74.4,0\r\n",
        "# soil_adc_wet=1500\r\n",
        "R,0,2500,2245,70.1,28.4,74.4,0\r\n",
    ]
    serial_collector.record_lines(lines, store, clock=lambda: NOW)

    assert [s["firmware"]["soil_adc_wet"] for s in store.site.sessions] == ["1639", "1500"]


def test_note_command_writes_the_event(tmp_path, monkeypatch):
    monkeypatch.setattr("avonitor_ml.tasks.irrigation.node_readings.READINGS_DIR", tmp_path)
    serial_collector.main(["note", "--node-id", "nodo-lab-01", "Llovió fuerte"])
    assert "Llovió fuerte" in (tmp_path / "nodo-lab-01" / "events.csv").read_text(encoding="utf-8")
