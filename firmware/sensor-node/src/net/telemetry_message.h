// Mensaje telemetry.v2 (contracts/schemas/telemetry.v2.json) armado sin Arduino
// ni memoria dinámica, para probarlo en el PC (env native). No conoce pines ni
// sensores: recibe la lectura ya hecha.
#pragma once

#include <stddef.h>
#include <stdint.h>

// Cabe el mensaje más largo posible (node_id de 40, seq de 10 dígitos, todos los
// campos): ~260 caracteres. MQTT_BUFFER_BYTES (512) lo deja pasar con su cabecera.
constexpr size_t kTelemetryJsonMaxLen = 320;

// «2026-11-24T15:04:05Z» más el fin de cadena.
constexpr size_t kUtcIsoLen = 21;

// Una lectura del nodo tal como se guarda hasta publicarla.
struct TelemetryReading {
  uint32_t seq;
  bool soil_valid;
  uint16_t soil_adc_raw;
  float soil_moisture_pct;
  bool air_valid;
  float air_temperature_c;
  float air_humidity_pct;
  bool light_detected;
  bool rssi_valid;  // false si al medir no había Wi-Fi: rssi_dbm no se manda.
  int8_t rssi_dbm;
};

// true si el sensor respondió y su valor cabe en el rango del contrato. Uno fuera de
// rango (o NAN) no va en el mensaje: el ingestor rechazaría la lectura entera.
bool readingSoilOk(const TelemetryReading& reading);
bool readingAirOk(const TelemetryReading& reading);

// Escribe `epoch_s` (segundos UTC desde 1970) como «AAAA-MM-DDThh:mm:ssZ» en
// `out`. Devuelve false si `size` < kUtcIsoLen. No usa gmtime_r: MinGW no la
// tiene y las pruebas nativas corren también en Windows.
bool formatUtcIso(uint32_t epoch_s, char* out, size_t size);

// Arma el telemetry.v2 de `reading` medido en `epoch_s`. Un sensor que falló
// (valid = false, NAN o fuera del rango del contrato) NO va en `readings`: el
// contrato no admite null y un 0 parecería una medida. Devuelve los caracteres escritos o 0 si no cabe; es
// mejor no publicar que mandar un JSON cortado.
size_t formatTelemetryJson(const char* node_id, uint32_t epoch_s, const TelemetryReading& reading,
                           char* out, size_t size);
