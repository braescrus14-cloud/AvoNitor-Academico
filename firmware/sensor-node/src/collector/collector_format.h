// Línea CSV del modo recolección (env collector): una lectura por línea, por el
// puerto serie, para que el PC la guarde como dataset de entrenamiento
// (ml/src/avonitor_ml/tasks/irrigation/node_readings.py). Sin Arduino, para
// probarla en el PC.
//
// Formato (versión COLLECTOR_FORMAT_VERSION):
//   R,<seq>,<uptime_ms>,<soil_adc_raw>,<soil_moisture_pct>,<air_temperature_c>,
//     <air_humidity_pct>,<light_detected>
// Un sensor que falló deja sus campos VACÍOS, nunca un 0 que parezca una medida.
// light_detected es 1 o 0. Las líneas que empiezan con «#» son comentarios.
#pragma once

#include <stddef.h>
#include <stdint.h>

constexpr uint8_t COLLECTOR_FORMAT_VERSION = 1;

struct CollectorReading {
  uint32_t seq;
  uint32_t uptime_ms;
  bool soil_valid;
  uint16_t soil_adc_raw;
  float soil_moisture_pct;
  bool air_valid;
  float air_temperature_c;
  float air_humidity_pct;
  bool light_detected;
};

// Escribe la línea (sin salto de línea) en `out` y devuelve cuántos caracteres
// ocupó. Devuelve 0 si no cabe en `size`: es mejor perder una línea que mandar
// una cortada que el PC guarde con columnas corridas.
size_t formatCollectorLine(const CollectorReading& reading, char* out, size_t size);
