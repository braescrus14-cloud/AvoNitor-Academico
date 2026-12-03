#include "soil.h"

#include <Arduino.h>
#include <math.h>

#include "sensor_math.h"

namespace {
// Tope del búfer de muestras en la pila; SOIL_SAMPLES (15) cabe de sobra.
constexpr uint8_t kMaxSamples = 32;
}  // namespace

SoilSensor::SoilSensor(uint8_t pin, uint16_t adc_dry, uint16_t adc_wet, uint8_t samples)
    : pin_(pin),
      adc_dry_(adc_dry),
      adc_wet_(adc_wet),
      samples_(samples > kMaxSamples ? kMaxSamples : samples) {}

void SoilSensor::begin() {
  // Igual que el prototipo v1.5: 12 bits y atenuación de 11 dB (rango ~0-3,3 V).
  analogReadResolution(12);
  analogSetPinAttenuation(pin_, ADC_11db);
}

SoilReading SoilSensor::read() {
  // TODO(hub: Leer los sensores y controlar el relé en el ESP32): confirmar la
  // lectura con el Wi-Fi encendido, decidir la pausa entre muestras (v1.5 usaba
  // 10 ms, que frena el bucle 150 ms) y descartar lecturas fuera de rango (RF-21).
  uint16_t samples[kMaxSamples];
  for (uint8_t i = 0; i < samples_; ++i) samples[i] = static_cast<uint16_t>(analogRead(pin_));
  const uint16_t adc = averageSamples(samples, samples_);
  const float pct = soilMoisturePct(adc, adc_dry_, adc_wet_);
  return SoilReading{!isnan(pct), adc, pct};
}
