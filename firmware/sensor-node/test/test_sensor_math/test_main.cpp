// Conversión del YL-100 con la calibración del prototipo v1.5 y la luz digital.
#include <math.h>
#include <unity.h>

#include "defaults.h"
#include "sensors/sensor_math.h"

void setUp() {}
void tearDown() {}

void test_dry_calibration_is_zero_percent() {
  TEST_ASSERT_EQUAL_FLOAT(0.0f, soilMoisturePct(SOIL_ADC_DRY, SOIL_ADC_DRY, SOIL_ADC_WET));
}

void test_wet_calibration_is_hundred_percent() {
  TEST_ASSERT_EQUAL_FLOAT(100.0f, soilMoisturePct(SOIL_ADC_WET, SOIL_ADC_DRY, SOIL_ADC_WET));
}

void test_midpoint_is_fifty_percent() {
  const uint16_t mid = (SOIL_ADC_DRY + SOIL_ADC_WET) / 2;  // 2867
  TEST_ASSERT_FLOAT_WITHIN(0.05f, 50.0f, soilMoisturePct(mid, SOIL_ADC_DRY, SOIL_ADC_WET));
}

void test_contract_example_reading() {
  // contracts/examples/telemetry.json: soil_adc_raw 3149 con esta calibración.
  TEST_ASSERT_FLOAT_WITHIN(0.1f, 38.5f, soilMoisturePct(3149, SOIL_ADC_DRY, SOIL_ADC_WET));
}

void test_wetter_than_calibration_is_clamped_to_hundred() {
  TEST_ASSERT_EQUAL_FLOAT(100.0f, soilMoisturePct(0, SOIL_ADC_DRY, SOIL_ADC_WET));
  TEST_ASSERT_EQUAL_FLOAT(100.0f, soilMoisturePct(1000, SOIL_ADC_DRY, SOIL_ADC_WET));
}

void test_drier_than_calibration_is_clamped_to_zero() {
  TEST_ASSERT_EQUAL_FLOAT(0.0f, soilMoisturePct(4095, 3800, SOIL_ADC_WET));
}

void test_broken_calibration_gives_nan_instead_of_a_number() {
  TEST_ASSERT_TRUE(isnan(soilMoisturePct(2000, 1639, 4095)));
  TEST_ASSERT_TRUE(isnan(soilMoisturePct(2000, 2000, 2000)));
}

void test_average_of_samples() {
  const uint16_t samples[] = {4095, 4095, 4095, 4093};
  TEST_ASSERT_EQUAL_UINT16(4094, averageSamples(samples, 4));
}

void test_average_does_not_overflow_with_many_max_samples() {
  uint16_t samples[32];
  for (uint16_t& s : samples) s = SOIL_ADC_MAX;
  TEST_ASSERT_EQUAL_UINT16(SOIL_ADC_MAX, averageSamples(samples, 32));
}

void test_average_without_samples_is_zero() {
  TEST_ASSERT_EQUAL_UINT16(0, averageSamples(nullptr, 0));
}

void test_light_module_is_active_low() {
  TEST_ASSERT_TRUE(lightDetected(false, true));   // DO en LOW = hay luz.
  TEST_ASSERT_FALSE(lightDetected(true, true));   // DO en HIGH = oscuridad.
  TEST_ASSERT_TRUE(lightDetected(true, false));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_dry_calibration_is_zero_percent);
  RUN_TEST(test_wet_calibration_is_hundred_percent);
  RUN_TEST(test_midpoint_is_fifty_percent);
  RUN_TEST(test_contract_example_reading);
  RUN_TEST(test_wetter_than_calibration_is_clamped_to_hundred);
  RUN_TEST(test_drier_than_calibration_is_clamped_to_zero);
  RUN_TEST(test_broken_calibration_gives_nan_instead_of_a_number);
  RUN_TEST(test_average_of_samples);
  RUN_TEST(test_average_does_not_overflow_with_many_max_samples);
  RUN_TEST(test_average_without_samples_is_zero);
  RUN_TEST(test_light_module_is_active_low);
  return UNITY_END();
}
