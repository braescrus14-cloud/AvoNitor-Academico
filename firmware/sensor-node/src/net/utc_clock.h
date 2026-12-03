// Hora UTC del nodo por NTP: telemetry.v2 exige `ts` en UTC y el ESP32 no tiene
// reloj con batería. Sin la hora el nodo sigue midiendo y guarda las lecturas
// (TelemetryBuffer); se publican cuando el reloj queda en hora.
#pragma once

#include <stdint.h>

class UtcClock {
 public:
  // Llamar en cada vuelta del bucle: arranca el SNTP la primera vez que hay
  // Wi-Fi. Después el núcleo lo resincroniza solo cada hora.
  void update();

  // Devuelve true y los segundos UTC desde 1970 si el reloj ya está en hora.
  bool now(uint32_t* epoch_s) const;

 private:
  bool started_ = false;
};
