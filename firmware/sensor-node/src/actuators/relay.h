// Relé de la bomba de riego con las salvaguardas de AGENTS.md: arranca apagado,
// solo enciende con una duración entre 1 s y el tope, y se apaga solo al
// cumplirla aunque se pierda la red o el bucle principal se demore.
#pragma once

#include <esp_timer.h>
#include <stdint.h>

#include "relay_guard.h"

class Relay {
 public:
  Relay(uint8_t pin, bool active_low, uint32_t max_duration_s);

  // Lo PRIMERO que corre al encender: deja el pin en reposo antes de volverlo
  // salida, para que la bomba no dé un pulso al arrancar.
  void begin();

  // Enciende la bomba durante `duration_s`. Rechaza 0, más que el tope o un
  // riego ya en curso, y en ese caso no toca el pin.
  RelayStartResult start(uint32_t duration_s);

  // Apagado normal (orden de la API o fin del riego).
  void stop();

  // Parada de emergencia: apaga ya, sin importar el estado. La usan la pérdida
  // de conexión, el portal y el borrado de la configuración.
  void emergencyStop();

  // Llamar en cada vuelta del bucle: apaga si se cumplió el tiempo. Devuelve
  // true en la vuelta en la que el riego terminó por tiempo (para el ack
  // `completed`).
  bool update();

  bool isOn() const { return guard_.isOn(); }
  uint32_t remainingMs() const;

 private:
  void writeIdle();
  void writeActive();
  static void onTimerExpired(void* arg);

  uint8_t pin_;
  bool active_low_;
  RelayGuard guard_;
  esp_timer_handle_t timer_ = nullptr;
};
