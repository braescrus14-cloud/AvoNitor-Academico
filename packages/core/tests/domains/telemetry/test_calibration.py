"""Del ADC de la sonda al porcentaje, y cuándo se baja solo el punto mojado (ADR 0015)."""

from decimal import Decimal

import pytest

from avonitor_core.domains.telemetry.calibration import (
    FIRMWARE_DRY_ADC,
    FIRMWARE_WET_ADC,
    MIN_SAMPLES,
    learned_wet_adc,
    soil_pct,
)


@pytest.mark.parametrize(
    ("adc", "pct"),
    [(4095, "0.00"), (1639, "100.00"), (1168, "100.00"), (2867, "50.00"), (5000, "0.00")],
)
def test_the_percentage_is_the_firmware_formula_clamped(adc, pct):
    assert soil_pct(adc, FIRMWARE_DRY_ADC, FIRMWARE_WET_ADC) == Decimal(pct)


def test_a_dry_point_below_the_wet_one_is_an_error():
    with pytest.raises(ValueError, match="mayor que el mojado"):
        soil_pct(2000, 1500, 1639)


def test_the_wet_point_learns_from_the_field_data_of_25_11():
    """`nodo-esp32-001` después del riego a mano: el ADC fue de 1168 a 1603 y todo quedaba en
    100 %. Con lo aprendido, lo más mojado sostenido marca 100 % y el resto baja de ahí."""
    adcs = [4095] * 300 + [1168, 1174] + list(range(1287, 1306)) * 6 + list(range(1438, 1604))
    wet = learned_wet_adc(adcs, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC)
    assert wet is not None and 1168 <= wet < 1290
    assert soil_pct(1290, FIRMWARE_DRY_ADC, wet) < Decimal("100")
    assert soil_pct(1603, FIRMWARE_DRY_ADC, wet) < soil_pct(1290, FIRMWARE_DRY_ADC, wet)


def test_a_loose_probe_or_few_readings_teach_nothing():
    assert learned_wet_adc([4095] * 500, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) is None
    few = [1200] * (MIN_SAMPLES - 1)
    assert learned_wet_adc(few, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) is None


def test_the_wet_point_only_goes_down():
    """Un suelo que no se moja tanto no sube el punto mojado: estiraría lo seco hasta 100 %."""
    drier = [2500] * 200
    assert learned_wet_adc(drier, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) is None
    # Un cambio de unos pocos puntos de ADC no vale recalcular el histórico.
    assert learned_wet_adc([1630] * 200, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) is None


def test_a_short_circuit_or_salty_water_is_not_learned_as_wet_soil():
    """Por debajo de 400 de ADC es un corto o fertirriego: aprenderlo haría regar de más."""
    assert learned_wet_adc([250] * 500, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) is None


def test_one_noisy_spike_does_not_drag_the_wet_point():
    adcs = [300] + [1300] * 199
    assert learned_wet_adc(adcs, FIRMWARE_WET_ADC, FIRMWARE_DRY_ADC) == 1300
