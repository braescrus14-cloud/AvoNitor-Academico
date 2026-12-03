// Gestos del botón BOOT: un toque no hace nada, 5 s abre el portal y 10 s borra
// la configuración; se decide al soltar.
#include <unity.h>

#include "defaults.h"
#include "net/button_gesture.h"

void setUp() {}
void tearDown() {}

namespace {
ButtonGesture pressFor(uint32_t held_ms) {
  ButtonGestureDetector detector(BUTTON_PORTAL_HOLD_MS, BUTTON_FACTORY_RESET_HOLD_MS);
  detector.update(true, 1000);
  detector.update(true, 1000 + held_ms);
  return detector.update(false, 1000 + held_ms);
}
}  // namespace

void test_short_press_does_nothing() {
  TEST_ASSERT_EQUAL(ButtonGesture::None, pressFor(4999));
}

void test_five_seconds_opens_the_portal() {
  TEST_ASSERT_EQUAL(ButtonGesture::OpenPortal, pressFor(5000));
  TEST_ASSERT_EQUAL(ButtonGesture::OpenPortal, pressFor(9999));
}

void test_ten_seconds_erases_the_configuration() {
  TEST_ASSERT_EQUAL(ButtonGesture::FactoryReset, pressFor(10000));
  TEST_ASSERT_EQUAL(ButtonGesture::FactoryReset, pressFor(60000));
}

void test_nothing_happens_while_still_pressed() {
  ButtonGestureDetector detector(BUTTON_PORTAL_HOLD_MS, BUTTON_FACTORY_RESET_HOLD_MS);
  detector.update(true, 0);
  TEST_ASSERT_EQUAL(ButtonGesture::None, detector.update(true, 12000));
  TEST_ASSERT_EQUAL(ButtonGesture::FactoryReset, detector.pending(12000));
}

void test_pending_follows_the_hold_for_the_led() {
  ButtonGestureDetector detector(BUTTON_PORTAL_HOLD_MS, BUTTON_FACTORY_RESET_HOLD_MS);
  TEST_ASSERT_EQUAL(ButtonGesture::None, detector.pending(0));
  detector.update(true, 0);
  TEST_ASSERT_EQUAL(ButtonGesture::None, detector.pending(1000));
  TEST_ASSERT_EQUAL(ButtonGesture::OpenPortal, detector.pending(6000));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_short_press_does_nothing);
  RUN_TEST(test_five_seconds_opens_the_portal);
  RUN_TEST(test_ten_seconds_erases_the_configuration);
  RUN_TEST(test_nothing_happens_while_still_pressed);
  RUN_TEST(test_pending_follows_the_hold_for_the_led);
  return UNITY_END();
}
