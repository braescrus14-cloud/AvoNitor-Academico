// Salvaguardas del relé (AGENTS.md, RF-16, RNF-14): sin duración no se riega,
// nunca más que el tope y el tiempo se cumple aunque millis() se desborde.
#include <unity.h>

#include "actuators/relay_guard.h"
#include "defaults.h"

void setUp() {}
void tearDown() {}

void test_rejects_zero_duration() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  TEST_ASSERT_EQUAL(RelayStartResult::RejectedZeroDuration, guard.start(0, 1000));
  TEST_ASSERT_FALSE(guard.isOn());
}

void test_accepts_normal_duration() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  TEST_ASSERT_EQUAL(RelayStartResult::Started, guard.start(300, 1000));
  TEST_ASSERT_TRUE(guard.isOn());
  TEST_ASSERT_EQUAL_UINT32(300000, guard.remainingMs(1000));
}

void test_accepts_exactly_the_cap() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  TEST_ASSERT_EQUAL(RelayStartResult::Started, guard.start(3600, 0));
}

void test_rejects_more_than_the_cap() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  TEST_ASSERT_EQUAL(RelayStartResult::RejectedTooLong, guard.start(3601, 0));
  TEST_ASSERT_FALSE(guard.isOn());
}

void test_rejects_start_while_on_so_commands_cannot_chain_past_the_cap() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  guard.start(3600, 0);
  TEST_ASSERT_EQUAL(RelayStartResult::RejectedAlreadyOn, guard.start(3600, 3500000));
  TEST_ASSERT_TRUE(guard.expired(3600000));
}

void test_expires_exactly_at_duration() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  guard.start(10, 5000);
  TEST_ASSERT_FALSE(guard.expired(14999));
  TEST_ASSERT_TRUE(guard.expired(15000));
  TEST_ASSERT_EQUAL_UINT32(0, guard.remainingMs(16000));
}

void test_expires_across_millis_overflow() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  const uint32_t start_ms = 0xFFFFFFFFu - 2000;  // 2 s antes del desborde.
  guard.start(5, start_ms);
  TEST_ASSERT_FALSE(guard.expired(start_ms + 4999));
  TEST_ASSERT_TRUE(guard.expired(start_ms + 5000));  // Ya desbordado.
}

void test_stop_ends_irrigation_and_allows_a_new_one() {
  RelayGuard guard(IRRIGATION_MAX_DURATION_S);
  guard.start(60, 0);
  guard.stop();
  TEST_ASSERT_FALSE(guard.isOn());
  TEST_ASSERT_FALSE(guard.expired(120000));
  TEST_ASSERT_EQUAL(RelayStartResult::Started, guard.start(60, 1000));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_rejects_zero_duration);
  RUN_TEST(test_accepts_normal_duration);
  RUN_TEST(test_accepts_exactly_the_cap);
  RUN_TEST(test_rejects_more_than_the_cap);
  RUN_TEST(test_rejects_start_while_on_so_commands_cannot_chain_past_the_cap);
  RUN_TEST(test_expires_exactly_at_duration);
  RUN_TEST(test_expires_across_millis_overflow);
  RUN_TEST(test_stop_ends_irrigation_and_allows_a_new_one);
  return UNITY_END();
}
