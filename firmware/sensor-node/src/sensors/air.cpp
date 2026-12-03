#include "air.h"

#include <math.h>

AirSensor::AirSensor(uint8_t pin, uint8_t dht_type) : dht_(pin, dht_type) {}

void AirSensor::begin() { dht_.begin(); }

AirReading AirSensor::read() {
  // TODO(hub: Leer los sensores y controlar el relé en el ESP32): validar los
  // rangos de telemetry.v2 (-20 a 60 °C, 0 a 100 %) y omitir el campo si falla.
  const float temperature_c = dht_.readTemperature();
  const float humidity_pct = dht_.readHumidity();
  const bool valid = !isnan(temperature_c) && !isnan(humidity_pct);
  return AirReading{valid, temperature_c, humidity_pct};
}
