#include "sensor_math.h"

#include <math.h>

float soilMoisturePct(uint16_t adc, uint16_t adc_dry, uint16_t adc_wet) {
  if (adc_dry <= adc_wet) return NAN;
  const float pct = (static_cast<float>(adc_dry) - static_cast<float>(adc)) * 100.0f /
                    static_cast<float>(adc_dry - adc_wet);
  if (pct < 0.0f) return 0.0f;
  if (pct > 100.0f) return 100.0f;
  return pct;
}

uint16_t averageSamples(const uint16_t* samples, size_t count) {
  if (samples == nullptr || count == 0) return 0;
  uint32_t sum = 0;
  for (size_t i = 0; i < count; ++i) sum += samples[i];
  return static_cast<uint16_t>(sum / count);
}

bool lightDetected(bool do_level_high, bool active_low) {
  return active_low ? !do_level_high : do_level_high;
}
