// telemetry.v2 del nodo: lo valida el ingestor contra contracts/, así que un
// campo de más, un null o un JSON cortado hacen que se rechace la lectura.
#include <math.h>
#include <string.h>
#include <unity.h>

#include "net/telemetry_message.h"

void setUp() {}
void tearDown() {}

namespace {

// 2026-11-24T15:04:05Z
constexpr uint32_t kEpoch = 1795532645UL;

TelemetryReading fullReading() {
  return TelemetryReading{7, true, 2245, 75.3f, true, 28.4f, 74.4f, false, true, -67};
}

}  // namespace

void test_utc_iso_of_known_dates() {
  char ts[kUtcIsoLen];
  TEST_ASSERT_TRUE(formatUtcIso(0, ts, sizeof(ts)));
  TEST_ASSERT_EQUAL_STRING("1970-01-01T00:00:00Z", ts);
  TEST_ASSERT_TRUE(formatUtcIso(1704067200UL, ts, sizeof(ts)));
  TEST_ASSERT_EQUAL_STRING("2024-01-01T00:00:00Z", ts);
  // 29 de febrero de un año bisiesto.
  TEST_ASSERT_TRUE(formatUtcIso(1709251199UL, ts, sizeof(ts)));
  TEST_ASSERT_EQUAL_STRING("2024-02-29T23:59:59Z", ts);
  TEST_ASSERT_TRUE(formatUtcIso(kEpoch, ts, sizeof(ts)));
  TEST_ASSERT_EQUAL_STRING("2026-11-24T15:04:05Z", ts);
}

void test_utc_iso_rejects_a_short_buffer() {
  char ts[kUtcIsoLen - 1];
  TEST_ASSERT_FALSE(formatUtcIso(kEpoch, ts, sizeof(ts)));
}

void test_full_reading_has_every_field() {
  char json[kTelemetryJsonMaxLen];
  const size_t length =
      formatTelemetryJson("nodo-lab-01", kEpoch, fullReading(), json, sizeof(json));
  TEST_ASSERT_EQUAL_STRING(
      "{\"schema\":\"telemetry.v2\",\"node_id\":\"nodo-lab-01\",\"ts\":\"2026-11-24T15:04:05Z\","
      "\"seq\":7,\"readings\":{\"soil_moisture_pct\":75.3,\"soil_adc_raw\":2245,"
      "\"air_temperature_c\":28.4,\"air_humidity_pct\":74.4,\"light_detected\":false},"
      "\"rssi_dbm\":-67}",
      json);
  TEST_ASSERT_EQUAL(strlen(json), length);
}

void test_failed_sensors_are_left_out_not_sent_as_zero() {
  TelemetryReading reading = fullReading();
  reading.soil_valid = false;
  reading.air_valid = false;
  reading.light_detected = true;
  reading.rssi_valid = false;
  char json[kTelemetryJsonMaxLen];
  formatTelemetryJson("nodo-lab-01", kEpoch, reading, json, sizeof(json));
  TEST_ASSERT_EQUAL_STRING(
      "{\"schema\":\"telemetry.v2\",\"node_id\":\"nodo-lab-01\",\"ts\":\"2026-11-24T15:04:05Z\","
      "\"seq\":7,\"readings\":{\"light_detected\":true}}",
      json);
}

void test_nan_counts_as_a_failure_even_if_marked_valid() {
  TelemetryReading reading = fullReading();
  reading.air_humidity_pct = NAN;
  reading.soil_moisture_pct = NAN;
  char json[kTelemetryJsonMaxLen];
  formatTelemetryJson("nodo-lab-01", kEpoch, reading, json, sizeof(json));
  TEST_ASSERT_NULL(strstr(json, "soil_"));
  TEST_ASSERT_NULL(strstr(json, "air_"));
  TEST_ASSERT_NULL(strstr(json, "nan"));
}

void test_values_outside_the_contract_are_left_out() {
  // El ingestor rechaza el mensaje entero si un valor se sale del contrato: con
  // 61 °C se perderían también el suelo y la luz.
  TelemetryReading reading = fullReading();
  reading.air_temperature_c = 61.0f;
  reading.soil_moisture_pct = 100.5f;
  char json[kTelemetryJsonMaxLen];
  formatTelemetryJson("nodo-lab-01", kEpoch, reading, json, sizeof(json));
  TEST_ASSERT_EQUAL_STRING(
      "{\"schema\":\"telemetry.v2\",\"node_id\":\"nodo-lab-01\",\"ts\":\"2026-11-24T15:04:05Z\","
      "\"seq\":7,\"readings\":{\"light_detected\":false},\"rssi_dbm\":-67}",
      json);
}

void test_the_edges_of_the_contract_are_still_sent() {
  TelemetryReading reading = fullReading();
  reading.air_temperature_c = -20.0f;
  reading.air_humidity_pct = 100.0f;
  reading.soil_moisture_pct = 0.0f;
  TEST_ASSERT_TRUE(readingAirOk(reading));
  TEST_ASSERT_TRUE(readingSoilOk(reading));
  reading.air_temperature_c = -20.1f;
  reading.air_humidity_pct = -0.1f;
  TEST_ASSERT_FALSE(readingAirOk(reading));
  reading.soil_moisture_pct = NAN;
  TEST_ASSERT_FALSE(readingSoilOk(reading));
}

void test_longest_message_fits_the_buffer() {
  // Cada número con la mayor cantidad de caracteres posible.
  TelemetryReading reading = fullReading();
  reading.seq = 4294967295UL;
  reading.soil_adc_raw = 4095;
  reading.soil_moisture_pct = 100.0f;
  reading.air_temperature_c = -20.0f;
  reading.air_humidity_pct = 100.0f;
  reading.rssi_dbm = -128;
  const char* node_id = "nodo-con-un-nombre-largo-de-40-caractere";
  char json[kTelemetryJsonMaxLen];
  TEST_ASSERT_GREATER_THAN(0, formatTelemetryJson(node_id, kEpoch, reading, json, sizeof(json)));
}

void test_message_that_does_not_fit_returns_zero_and_empty_text() {
  char json[64];
  TEST_ASSERT_EQUAL(0,
                    formatTelemetryJson("nodo-lab-01", kEpoch, fullReading(), json, sizeof(json)));
  TEST_ASSERT_EQUAL_STRING("", json);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_utc_iso_of_known_dates);
  RUN_TEST(test_utc_iso_rejects_a_short_buffer);
  RUN_TEST(test_full_reading_has_every_field);
  RUN_TEST(test_failed_sensors_are_left_out_not_sent_as_zero);
  RUN_TEST(test_nan_counts_as_a_failure_even_if_marked_valid);
  RUN_TEST(test_values_outside_the_contract_are_left_out);
  RUN_TEST(test_the_edges_of_the_contract_are_still_sent);
  RUN_TEST(test_longest_message_fits_the_buffer);
  RUN_TEST(test_message_that_does_not_fit_returns_zero_and_empty_text);
  return UNITY_END();
}
