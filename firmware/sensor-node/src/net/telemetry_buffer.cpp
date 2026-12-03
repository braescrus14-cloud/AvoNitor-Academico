#include "telemetry_buffer.h"

bool TelemetryBuffer::push(const QueuedReading& item) {
  if (count_ == kCapacity) {
    items_[head_] = item;
    head_ = (head_ + 1) % kCapacity;
    return false;
  }
  items_[(head_ + count_) % kCapacity] = item;
  ++count_;
  return true;
}

const QueuedReading* TelemetryBuffer::front() const {
  return count_ == 0 ? nullptr : &items_[head_];
}

uint32_t TelemetryBuffer::frontEpochS(uint32_t now_epoch_s, uint32_t now_ms) {
  if (count_ == 0) return 0;
  QueuedReading& item = items_[head_];
  if (item.epoch_s == 0) item.epoch_s = readingEpochS(now_epoch_s, now_ms, item.taken_ms);
  return item.epoch_s;
}

void TelemetryBuffer::pop() {
  if (count_ == 0) return;
  head_ = (head_ + 1) % kCapacity;
  --count_;
}

uint32_t readingEpochS(uint32_t now_epoch_s, uint32_t now_ms, uint32_t taken_ms) {
  const uint32_t age_s = (now_ms - taken_ms) / 1000UL;
  return age_s > now_epoch_s ? 0 : now_epoch_s - age_s;
}
