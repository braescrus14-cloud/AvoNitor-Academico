#include "telemetry_message.h"

#include <stdarg.h>
#include <stdio.h>

namespace {

constexpr uint32_t kSecondsPerDay = 86400;

// Rangos de contracts/schemas/telemetry.v2.json. El ingestor rechaza el mensaje
// ENTERO si un valor se sale, así que uno fuera de rango se trata como falla del
// sensor y no se manda. El DHT22 mide de -40 a 80 °C: más allá de -20..60 es un
// dato raro (sol directo sobre la caja, sensor dañado), no una medida para el riego.
constexpr float kSoilMoistureMinPct = 0.0f;
constexpr float kSoilMoistureMaxPct = 100.0f;
constexpr float kAirTemperatureMinC = -20.0f;
constexpr float kAirTemperatureMaxC = 60.0f;
constexpr float kAirHumidityMinPct = 0.0f;
constexpr float kAirHumidityMaxPct = 100.0f;

// false con NAN: las comparaciones con NAN siempre dan false.
bool inRange(float value, float min, float max) { return value >= min && value <= max; }

// Agrega el texto con formato al final de `out` (que ya tiene `*used`
// caracteres). Devuelve false si no cabe, y entonces el mensaje se descarta.
bool append(char* out, size_t size, size_t* used, const char* format, ...)
    __attribute__((format(printf, 4, 5)));

bool append(char* out, size_t size, size_t* used, const char* format, ...) {
  if (*used >= size) return false;
  va_list args;
  va_start(args, format);
  const int written = vsnprintf(out + *used, size - *used, format, args);
  va_end(args);
  if (written < 0 || static_cast<size_t>(written) >= size - *used) return false;
  *used += static_cast<size_t>(written);
  return true;
}

}  // namespace

bool readingSoilOk(const TelemetryReading& reading) {
  return reading.soil_valid &&
         inRange(reading.soil_moisture_pct, kSoilMoistureMinPct, kSoilMoistureMaxPct);
}

bool readingAirOk(const TelemetryReading& reading) {
  return reading.air_valid &&
         inRange(reading.air_temperature_c, kAirTemperatureMinC, kAirTemperatureMaxC) &&
         inRange(reading.air_humidity_pct, kAirHumidityMinPct, kAirHumidityMaxPct);
}

bool formatUtcIso(uint32_t epoch_s, char* out, size_t size) {
  if (out == nullptr || size < kUtcIsoLen) return false;
  const uint32_t days = epoch_s / kSecondsPerDay;
  const uint32_t day_s = epoch_s % kSecondsPerDay;

  // Días desde 1970 → fecha civil (algoritmo «civil_from_days» de Howard
  // Hinnant, con eras de 400 años que empiezan el 1 de marzo).
  const int64_t z = static_cast<int64_t>(days) + 719468;
  const int64_t era = z / 146097;
  const int64_t day_of_era = z - era * 146097;
  const int64_t year_of_era =
      (day_of_era - day_of_era / 1460 + day_of_era / 36524 - day_of_era / 146096) / 365;
  const int64_t day_of_year =
      day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
  const int64_t month_index = (5 * day_of_year + 2) / 153;
  const int64_t day = day_of_year - (153 * month_index + 2) / 5 + 1;
  const int64_t month = month_index < 10 ? month_index + 3 : month_index - 9;
  const int64_t year = year_of_era + era * 400 + (month <= 2 ? 1 : 0);

  const int written = snprintf(out, size, "%04d-%02d-%02dT%02u:%02u:%02uZ", static_cast<int>(year),
                               static_cast<int>(month), static_cast<int>(day),
                               static_cast<unsigned>(day_s / 3600),
                               static_cast<unsigned>((day_s % 3600) / 60),
                               static_cast<unsigned>(day_s % 60));
  return written == static_cast<int>(kUtcIsoLen - 1);
}

size_t formatTelemetryJson(const char* node_id, uint32_t epoch_s, const TelemetryReading& reading,
                           char* out, size_t size) {
  if (node_id == nullptr || out == nullptr || size == 0) return 0;
  out[0] = '\0';
  char ts[kUtcIsoLen];
  if (!formatUtcIso(epoch_s, ts, sizeof(ts))) return 0;

  // El DHT22 a veces entrega solo uno de los dos valores como NAN o fuera de rango:
  // también es falla, y se descartan los dos porque vienen de la misma lectura.
  const bool soil = readingSoilOk(reading);
  const bool air = readingAirOk(reading);

  size_t used = 0;
  bool ok = append(out, size, &used,
                   "{\"schema\":\"telemetry.v2\",\"node_id\":\"%s\",\"ts\":\"%s\",\"seq\":%lu,"
                   "\"readings\":{",
                   node_id, ts, static_cast<unsigned long>(reading.seq));
  if (ok && soil) {
    ok = append(out, size, &used, "\"soil_moisture_pct\":%.1f,\"soil_adc_raw\":%u,",
                static_cast<double>(reading.soil_moisture_pct),
                static_cast<unsigned>(reading.soil_adc_raw));
  }
  if (ok && air) {
    ok = append(out, size, &used, "\"air_temperature_c\":%.1f,\"air_humidity_pct\":%.1f,",
                static_cast<double>(reading.air_temperature_c),
                static_cast<double>(reading.air_humidity_pct));
  }
  // La luz siempre se sabe (es una entrada digital): cierra `readings` sin coma
  // colgando aunque fallen los otros sensores.
  if (ok) {
    ok = append(out, size, &used, "\"light_detected\":%s}",
                reading.light_detected ? "true" : "false");
  }
  if (ok && reading.rssi_valid) {
    ok = append(out, size, &used, ",\"rssi_dbm\":%d", static_cast<int>(reading.rssi_dbm));
  }
  if (ok) ok = append(out, size, &used, "}");
  if (!ok) {
    out[0] = '\0';
    return 0;
  }
  return used;
}
