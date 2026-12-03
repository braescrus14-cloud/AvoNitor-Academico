// Temperatura y humedad del aire con el DHT22. No conoce MQTT: solo mide.
#pragma once

#include <DHT.h>
#include <stdint.h>

struct AirReading {
  bool valid;               // false si el DHT22 no respondió (devuelve NAN).
  float temperature_c;      // air_temperature_c en telemetry.v2.
  float humidity_pct;       // air_humidity_pct en telemetry.v2.
};

class AirSensor {
 public:
  AirSensor(uint8_t pin, uint8_t dht_type);
  void begin();
  AirReading read();

 private:
  DHT dht_;
};
