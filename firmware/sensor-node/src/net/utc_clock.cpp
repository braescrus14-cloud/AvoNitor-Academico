#include "utc_clock.h"

#include <Arduino.h>
#include <WiFi.h>
#include <time.h>

#include "defaults.h"

void UtcClock::update() {
  if (started_ || WiFi.status() != WL_CONNECTED) return;
  // Desfase 0 y sin horario de verano: el contrato pide UTC; la web convierte
  // a la hora local.
  configTime(0, 0, NTP_SERVER_PRIMARY, NTP_SERVER_SECONDARY);
  started_ = true;
  Serial.println(F("[reloj] sincronizando la hora por NTP"));
}

bool UtcClock::now(uint32_t* epoch_s) const {
  const time_t current = time(nullptr);
  // Antes de la primera respuesta del NTP el reloj cuenta desde 1970.
  if (current < static_cast<time_t>(CLOCK_VALID_AFTER_EPOCH_S)) return false;
  *epoch_s = static_cast<uint32_t>(current);
  return true;
}
