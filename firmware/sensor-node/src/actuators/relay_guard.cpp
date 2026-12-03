#include "relay_guard.h"

RelayStartResult RelayGuard::start(uint32_t duration_s, uint32_t now_ms) {
  if (duration_s == 0) return RelayStartResult::RejectedZeroDuration;
  if (duration_s > max_duration_s_) return RelayStartResult::RejectedTooLong;
  if (on_) return RelayStartResult::RejectedAlreadyOn;
  on_ = true;
  started_ms_ = now_ms;
  duration_ms_ = duration_s * 1000UL;
  return RelayStartResult::Started;
}

bool RelayGuard::expired(uint32_t now_ms) const {
  return on_ && (now_ms - started_ms_) >= duration_ms_;
}

uint32_t RelayGuard::remainingMs(uint32_t now_ms) const {
  if (!on_) return 0;
  const uint32_t elapsed_ms = now_ms - started_ms_;
  return elapsed_ms >= duration_ms_ ? 0 : duration_ms_ - elapsed_ms;
}
