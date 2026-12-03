#include "mqtt_topics.h"

#include <stdio.h>

bool buildTopic(char* out, size_t out_size, const char* farm_id, const char* node_id,
                const char* channel) {
  if (out == nullptr || out_size == 0) return false;
  const int written = snprintf(out, out_size, "avonitor/v1/%s/%s/%s", farm_id, node_id, channel);
  if (written < 0 || static_cast<size_t>(written) >= out_size) {
    out[0] = '\0';
    return false;
  }
  return true;
}

uint32_t retryDelayMs(uint8_t attempt, uint32_t base_ms, uint32_t max_ms, uint32_t jitter_ms) {
  uint32_t delay_ms = base_ms;
  for (uint8_t i = 0; i < attempt && delay_ms < max_ms; ++i) {
    delay_ms = delay_ms > max_ms / 2 ? max_ms : delay_ms * 2;
  }
  if (delay_ms > max_ms) delay_ms = max_ms;
  const uint32_t room = max_ms - delay_ms;
  return delay_ms + (jitter_ms < room ? jitter_ms : room);
}
