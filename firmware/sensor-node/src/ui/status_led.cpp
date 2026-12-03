#include "status_led.h"

#include <Arduino.h>

namespace {
uint32_t halfPeriodMs(LedPattern pattern) {
  switch (pattern) {
    case LedPattern::SlowBlink:
      return 1000;
    case LedPattern::FastBlink:
      return 200;
    case LedPattern::Flicker:
      return 60;
    default:
      return 0;
  }
}
}  // namespace

void StatusLed::begin() {
  pinMode(pin_, OUTPUT);
  digitalWrite(pin_, LOW);
}

void StatusLed::update(uint32_t now_ms) {
  bool on = pattern_ == LedPattern::Solid;
  const uint32_t half_ms = halfPeriodMs(pattern_);
  if (half_ms > 0) on = (now_ms / half_ms) % 2 == 0;
  digitalWrite(pin_, on ? HIGH : LOW);
}
