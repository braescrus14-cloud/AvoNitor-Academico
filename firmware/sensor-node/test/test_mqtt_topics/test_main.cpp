// Tópicos de contracts/mqtt-topics.md y espera exponencial entre reintentos.
#include <string.h>
#include <unity.h>

#include "defaults.h"
#include "net/mqtt_topics.h"

void setUp() {}
void tearDown() {}

void test_builds_contract_topics() {
  char topic[kTopicMaxLen];
  TEST_ASSERT_TRUE(buildTopic(topic, sizeof(topic), "finca-uts", "nodo-01", kChannelTelemetry));
  TEST_ASSERT_EQUAL_STRING("avonitor/v1/finca-uts/nodo-01/telemetry", topic);
  TEST_ASSERT_TRUE(buildTopic(topic, sizeof(topic), "finca-uts", "nodo-01", kChannelIrrigationAck));
  TEST_ASSERT_EQUAL_STRING("avonitor/v1/finca-uts/nodo-01/cmd/irrigation/ack", topic);
}

void test_longest_ids_fit() {
  char id[41];
  memset(id, 'a', 40);
  id[40] = '\0';
  char topic[kTopicMaxLen];
  TEST_ASSERT_TRUE(buildTopic(topic, sizeof(topic), id, id, kChannelIrrigationAck));
}

void test_does_not_leave_a_truncated_topic() {
  char topic[20];
  TEST_ASSERT_FALSE(buildTopic(topic, sizeof(topic), "finca-uts", "nodo-01", kChannelStatus));
  TEST_ASSERT_EQUAL_STRING("", topic);
}

void test_retry_delay_doubles_until_the_cap() {
  TEST_ASSERT_EQUAL_UINT32(1000, retryDelayMs(0, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, 0));
  TEST_ASSERT_EQUAL_UINT32(2000, retryDelayMs(1, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, 0));
  TEST_ASSERT_EQUAL_UINT32(32000, retryDelayMs(5, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, 0));
  TEST_ASSERT_EQUAL_UINT32(60000, retryDelayMs(6, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, 0));
  TEST_ASSERT_EQUAL_UINT32(60000, retryDelayMs(255, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, 0));
}

void test_jitter_never_passes_the_cap() {
  TEST_ASSERT_EQUAL_UINT32(1500, retryDelayMs(0, 1000, 60000, 500));
  TEST_ASSERT_EQUAL_UINT32(60000, retryDelayMs(10, 1000, 60000, 999));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_builds_contract_topics);
  RUN_TEST(test_longest_ids_fit);
  RUN_TEST(test_does_not_leave_a_truncated_topic);
  RUN_TEST(test_retry_delay_doubles_until_the_cap);
  RUN_TEST(test_jitter_never_passes_the_cap);
  return UNITY_END();
}
