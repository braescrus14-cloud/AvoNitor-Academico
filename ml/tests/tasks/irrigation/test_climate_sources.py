import json

import pytest

from avonitor_ml.tasks.irrigation import climate_sources

ONI_TEXT = """SEAS  YR   TOTAL   ANOM
  DJF 2016  29.01   2.48
  JFM 2016  28.88   2.14
  NDJ 2021  25.70  -1.00
"""


def test_parse_oni_maps_each_season_to_its_middle_month():
    oni = climate_sources.parse_oni(ONI_TEXT)
    assert oni.to_dict("records") == [
        {"year": 2016, "month": 1, "oni": 2.48},
        {"year": 2016, "month": 2, "oni": 2.14},
        {"year": 2021, "month": 12, "oni": -1.0},
    ]


def test_parse_oni_rejects_text_without_rows():
    with pytest.raises(ValueError, match="ONI"):
        climate_sources.parse_oni("SEAS YR TOTAL ANOM\n")


def test_hourly_frame_reads_open_meteo_payload():
    payload = json.dumps(
        {
            "elevation": 1988.0,
            "hourly": {"time": ["2024-01-01T00:00", "2024-01-01T01:00"], "precipitation": [0, 1.2]},
        }
    ).encode()
    frame, elevation = climate_sources._hourly_frame(payload, ("precipitation",))
    assert elevation == 1988.0
    assert frame["precipitation"].tolist() == [0, 1.2]


def test_hourly_frame_rejects_an_error_or_a_missing_variable():
    error = json.dumps({"error": True, "reason": "Parameter out of range"}).encode()
    with pytest.raises(ValueError, match="out of range"):
        climate_sources._hourly_frame(error, ("precipitation",))
    partial = json.dumps({"elevation": 1, "hourly": {"time": ["2024-01-01T00:00"]}}).encode()
    with pytest.raises(ValueError, match="precipitation"):
        climate_sources._hourly_frame(partial, ("precipitation",))


def test_power_monthly_drops_the_annual_row_and_missing_months():
    payload = json.dumps(
        {
            "properties": {
                "parameter": {"PRECTOTCORR": {"202301": 2.0, "202302": -999.0, "202313": 3.0}}
            }
        }
    ).encode()
    monthly = climate_sources.parse_power_monthly(payload)
    assert monthly.to_dict("records") == [{"year": 2023, "month": 1, "rain_mm": 62.0}]
