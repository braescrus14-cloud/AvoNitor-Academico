// Humedad del suelo con el YL-100 por el ADC1. No conoce MQTT: solo mide.
#pragma once

#include <stdint.h>

struct SoilReading {
  bool valid;
  uint16_t adc_raw;         // 0-4095, va en telemetry.v2 como soil_adc_raw.
  float moisture_pct;       // 0-100, va como soil_moisture_pct.
};

class SoilSensor {
 public:
  SoilSensor(uint8_t pin, uint16_t adc_dry, uint16_t adc_wet, uint8_t samples);
  void begin();
  SoilReading read();

 private:
  uint8_t pin_;
  uint16_t adc_dry_;
  uint16_t adc_wet_;
  uint8_t samples_;
};
