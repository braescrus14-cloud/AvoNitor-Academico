"""Calibración de la sonda por nodo: aplicarla, ajustarla sola y corregirla a mano (ADR 0015)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from avonitor_core.domains.auth import passwords
from avonitor_core.domains.auth.schemas import AdminCreate
from avonitor_core.domains.auth.service import AuthService
from avonitor_core.domains.telemetry.calibration import FIRMWARE_WET_ADC
from avonitor_core.domains.telemetry.schemas import SoilCalibrationValues
from avonitor_core.domains.telemetry.service import TelemetryService

from .test_service import T0, reading

NOW = T0 + timedelta(days=1)


def wet_readings(service, node_id, adcs):
    """Lecturas una por minuto con esos ADC; el nodo las manda con su calibración de fábrica,
    así que todas las mojadas llegan en 100 %."""
    for minute, adc in enumerate(adcs):
        service.record_reading(
            reading(node_id, minute, seq=minute, soil_adc_raw=adc, soil_moisture_pct=Decimal(100))
        )


def stored_pcts(service, node_id):
    return [r.soil_moisture_pct for r in service.latest_readings(node_id, limit=500)]


def test_a_node_without_its_own_calibration_keeps_what_it_sent(session, node_id):
    service = TelemetryService(session)
    service.record_reading(reading(node_id, soil_adc_raw=2867, soil_moisture_pct=Decimal("50")))
    assert stored_pcts(service, node_id) == [Decimal("50.00")]
    assert service.calibration.calibration(node_id).source == "firmware"


def test_wet_soil_stuck_at_100_is_fixed_by_the_automatic_adjustment(session, node_id):
    service = TelemetryService(session)
    wet_readings(service, node_id, [1200] * 30 + [1500] * 60)
    assert set(stored_pcts(service, node_id)) == {Decimal(100)}

    assert service.calibration.auto_calibrate(node_id, NOW) is True
    calibration = service.calibration.calibration(node_id)
    assert (calibration.source, calibration.wet_adc) == ("auto", 1200)
    # El histórico se recalculó: lo más mojado en 100 % y lo demás por debajo.
    assert sorted(set(stored_pcts(service, node_id))) == [Decimal("89.64"), Decimal("100.00")]
    # Y las lecturas nuevas ya llegan con la calibración aprendida.
    service.record_reading(
        reading(node_id, 200, seq=200, soil_adc_raw=1500, soil_moisture_pct=Decimal(100))
    )
    assert stored_pcts(service, node_id)[0] == Decimal("89.64")
    # Sin datos nuevos más mojados, la siguiente corrida no cambia nada.
    assert service.calibration.auto_calibrate(node_id, NOW) is False


def test_old_readings_and_a_loose_probe_do_not_teach(session, node_id):
    service = TelemetryService(session)
    wet_readings(service, node_id, [4095] * 100)
    assert service.calibration.auto_calibrate(node_id, NOW) is False
    later = T0 + timedelta(days=30)
    wet_readings(service, node_id, [])
    assert service.calibration.auto_calibrate(node_id, later) is False


@pytest.fixture
def admin_id(session, monkeypatch):
    monkeypatch.setattr(passwords, "SCRYPT_N", 2**10)
    data = AdminCreate(name="Ana", email="ana@finca.co", password="una frase larga")
    return AuthService(session).create_admin(data).id


def test_a_manual_calibration_wins_and_the_automatic_one_leaves_it_alone(
    session, node_id, admin_id
):
    service = TelemetryService(session)
    wet_readings(service, node_id, [1000] * 100)
    values = SoilCalibrationValues(dry_adc=3500, wet_adc=1500)
    saved = service.calibration.set_manual(node_id, values, admin_id)
    assert (saved.source, saved.dry_adc, saved.wet_adc, saved.updated_by) == (
        "manual",
        3500,
        1500,
        admin_id,
    )
    assert service.calibration.auto_calibrate(node_id, NOW) is False
    assert service.calibration.calibration(node_id).wet_adc == 1500

    reset = service.calibration.reset(node_id, NOW)
    # Al volver a la automática no reaprende de las lecturas viejas, que pudieron dañarla.
    assert (reset.source, reset.wet_adc) == ("auto", FIRMWARE_WET_ADC)
    assert service.calibration.auto_calibrate(node_id, NOW) is False
    assert set(stored_pcts(service, node_id)) == {Decimal(100)}
    # Aprende solo de lo que llega después.
    for minute in range(100):
        service.record_reading(
            reading(
                node_id,
                24 * 60 + 10 + minute,
                seq=1000 + minute,
                soil_adc_raw=1100,
                soil_moisture_pct=Decimal(100),
            )
        )
    assert service.calibration.auto_calibrate(node_id, NOW + timedelta(hours=3)) is True
    assert service.calibration.calibration(node_id).wet_adc == 1100


def test_reset_without_data_goes_back_to_the_factory_values(session, node_id):
    service = TelemetryService(session)
    calibration = service.calibration.reset(node_id, NOW)
    assert (calibration.source, calibration.wet_adc) == ("auto", FIRMWARE_WET_ADC)


@pytest.mark.parametrize(("dry", "wet"), [(1500, 1600), (2000, 1600), (5000, 1000)])
def test_a_manual_calibration_must_make_sense(dry, wet):
    with pytest.raises(ValidationError):
        SoilCalibrationValues(dry_adc=dry, wet_adc=wet)
