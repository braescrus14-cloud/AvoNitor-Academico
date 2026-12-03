// Línea CSV del modo recolección: la lee el PC (node_readings.py), así que un
// cambio aquí rompe el dataset.
#include <math.h>
#include <string.h>
#include <unity.h>

#include "collector/collector_format.h"

void setUp() {}
void tearDown() {}

namespace {

CollectorReading fullReading() {
  return CollectorReading{7, 123456, true, 2245, 75.3f, true, 28.4f, 74.4f, false};
}

}  // namespace

void test_full_reading_has_every_column() {
  char line[96];
  const size_t length = formatCollectorLine(fullReading(), line, sizeof(line));
  TEST_ASSERT_EQUAL_STRING("R,7,123456,2245,75.3,28.4,74.4,0", line);
  TEST_ASSERT_EQUAL(strlen(line), length);
}

void test_failed_air_sensor_leaves_its_columns_empty() {
  CollectorReading reading = fullReading();
  reading.air_valid = false;
  reading.light_detected = true;
  char line[96];
  formatCollectorLine(reading, line, sizeof(line));
  TEST_ASSERT_EQUAL_STRING("R,7,123456,2245,75.3,,,1", line);
}

void test_nan_counts_as_a_failure_even_if_marked_valid() {
  CollectorReading reading = fullReading();
  reading.air_humidity_pct = NAN;
  reading.soil_moisture_pct = NAN;
  char line[96];
  formatCollectorLine(reading, line, sizeof(line));
  TEST_ASSERT_EQUAL_STRING("R,7,123456,,,,,0", line);
}

void test_line_that_does_not_fit_is_not_sent_cut() {
  char line[10];
  TEST_ASSERT_EQUAL(0, formatCollectorLine(fullReading(), line, sizeof(line)));
  TEST_ASSERT_EQUAL_STRING("", line);
}

void test_negative_temperature_keeps_its_sign() {
  CollectorReading reading = fullReading();
  reading.air_temperature_c = -2.5f;
  char line[96];
  formatCollectorLine(reading, line, sizeof(line));
  TEST_ASSERT_EQUAL_STRING("R,7,123456,2245,75.3,-2.5,74.4,0", line);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_full_reading_has_every_column);
  RUN_TEST(test_failed_air_sensor_leaves_its_columns_empty);
  RUN_TEST(test_nan_counts_as_a_failure_even_if_marked_valid);
  RUN_TEST(test_line_that_does_not_fit_is_not_sent_cut);
  RUN_TEST(test_negative_temperature_keeps_its_sign);
  return UNITY_END();
}
