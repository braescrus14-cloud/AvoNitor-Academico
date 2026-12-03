from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService
from avonitor_core.domains.weather.models import WeatherRecord

NOW = datetime(2026, 11, 19, 14, tzinfo=UTC)


@pytest.fixture
def farm(session):
    return FarmService(session).create_farm(
        FarmCreate(
            mqtt_farm_id="finca-uts",
            name="Finca UTS",
            municipality="Bucaramanga, Santander",
            latitude=Decimal("7.1193"),
            longitude=Decimal("-73.1227"),
        )
    )


def record(farm, **fields) -> WeatherRecord:
    values = {"record_type": "observation", "source": "open-meteo", "observed_at": NOW}
    return WeatherRecord(farm_id=farm.id, fetched_at=NOW, **{**values, **fields})


@pytest.mark.parametrize(
    "fields",
    [
        {"record_type": "forecast"},
        {"forecast_issued_at": NOW, "forecast_horizon_h": 1},
        {"precipitation_probability_pct": Decimal("101")},
        {"precipitation_mm": Decimal("-0.1")},
        {"et0_mm": Decimal("-0.01")},
    ],
    ids=["pronostico-sin-emision", "observacion-con-emision", "probabilidad", "lluvia", "et0"],
)
def test_database_rejects_inconsistent_weather(session, farm, fields):
    session.add(record(farm, **fields))
    with pytest.raises(IntegrityError):
        session.commit()


def test_the_same_hour_is_stored_once_per_kind(session, farm):
    forecast = {"record_type": "forecast", "forecast_issued_at": NOW, "forecast_horizon_h": 0}
    session.add_all([record(farm), record(farm, **forecast)])
    session.commit()
    session.add(record(farm))
    with pytest.raises(IntegrityError):
        session.commit()
