from contextlib import nullcontext
from decimal import Decimal

import pytest

from avonitor_core.domains.alerts import cli
from avonitor_core.domains.alerts.defaults import DEFAULT_RULES
from avonitor_core.domains.alerts.service import AlertService
from avonitor_core.domains.farms.schemas import FarmCreate
from avonitor_core.domains.farms.service import FarmService


@pytest.fixture
def farm_session(session, monkeypatch):
    for mqtt_farm_id in ("finca-uts", "finca-dos"):
        FarmService(session).create_farm(
            FarmCreate(
                mqtt_farm_id=mqtt_farm_id,
                name=mqtt_farm_id,
                municipality="Bucaramanga, Santander",
                latitude=Decimal("7.1"),
                longitude=Decimal("-73.1"),
            )
        )
    monkeypatch.setattr(cli, "SessionLocal", lambda: nullcontext(session))
    return session


def rule_count(session, mqtt_farm_id: str) -> int:
    farm = FarmService(session).get_farm(mqtt_farm_id)
    return len(AlertService(session).rules_of_farm(farm.id))


def test_the_command_gives_the_defaults_to_one_farm(farm_session, capsys):
    assert cli.main(["finca-uts"]) == 0
    assert rule_count(farm_session, "finca-uts") == len(DEFAULT_RULES)
    assert rule_count(farm_session, "finca-dos") == 0
    assert cli.main(["finca-uts"]) == 0
    assert "ya las tenía" in capsys.readouterr().out


def test_without_a_farm_it_covers_all_of_them(farm_session):
    assert cli.main([]) == 0
    assert rule_count(farm_session, "finca-dos") == len(DEFAULT_RULES)


def test_an_unknown_farm_exits_with_an_error(farm_session):
    assert cli.main(["finca-x"]) == 1
