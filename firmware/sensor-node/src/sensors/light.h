// Hay luz o no, con la salida digital DO del módulo LDR (sin lux).
#pragma once

#include <stdint.h>

class LightSensor {
 public:
  LightSensor(uint8_t pin, bool active_low) : pin_(pin), active_low_(active_low) {}
  void begin();
  // light_detected en telemetry.v2: true = hay luz.
  bool read();

 private:
  uint8_t pin_;
  bool active_low_;
};
