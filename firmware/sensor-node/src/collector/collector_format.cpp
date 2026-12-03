#include "collector_format.h"

#include <math.h>
#include <stdio.h>

size_t formatCollectorLine(const CollectorReading& reading, char* out, size_t size) {
  if (out == nullptr || size == 0) return 0;
  // Un NAN también es una falla: el DHT22 a veces entrega uno solo de los dos.
  const bool soil = reading.soil_valid && !isnan(reading.soil_moisture_pct);
  const bool air = reading.air_valid && !isnan(reading.air_temperature_c) &&
                   !isnan(reading.air_humidity_pct);

  char soil_fields[24] = ",";
  if (soil) {
    snprintf(soil_fields, sizeof(soil_fields), "%u,%.1f",
             static_cast<unsigned>(reading.soil_adc_raw),
             static_cast<double>(reading.soil_moisture_pct));
  }
  char air_fields[24] = ",";
  if (air) {
    snprintf(air_fields, sizeof(air_fields), "%.1f,%.1f",
             static_cast<double>(reading.air_temperature_c),
             static_cast<double>(reading.air_humidity_pct));
  }

  const int written = snprintf(out, size, "R,%lu,%lu,%s,%s,%d",
                               static_cast<unsigned long>(reading.seq),
                               static_cast<unsigned long>(reading.uptime_ms), soil_fields,
                               air_fields, reading.light_detected ? 1 : 0);
  if (written < 0 || static_cast<size_t>(written) >= size) {
    out[0] = '\0';
    return 0;
  }
  return static_cast<size_t>(written);
}
