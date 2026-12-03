// Reglas del relé de riego sin hardware: qué duración se acepta y cuándo se
// cumple el tiempo. Se separa de relay.cpp para probarla en el PC (env native).
#pragma once

#include <stdint.h>

enum class RelayStartResult : uint8_t {
  Started,
  RejectedZeroDuration,  // Sin duración no se riega: no hay forma de saber cuándo cortar.
  RejectedTooLong,       // Más que el tope (RF-16, RNF-14).
  RejectedAlreadyOn,     // Encadenar órdenes alargaría el riego más allá del tope.
};

class RelayGuard {
 public:
  explicit RelayGuard(uint32_t max_duration_s) : max_duration_s_(max_duration_s) {}

  // Acepta un riego de `duration_s` segundos que empieza en `now_ms` (millis()).
  RelayStartResult start(uint32_t duration_s, uint32_t now_ms);

  // Termina el riego, haya o no uno en curso.
  void stop() { on_ = false; }

  bool isOn() const { return on_; }

  // true si hay un riego en curso cuyo tiempo ya se cumplió. Funciona aunque
  // millis() se haya desbordado (cada ~49 días) porque compara diferencias.
  bool expired(uint32_t now_ms) const;

  uint32_t remainingMs(uint32_t now_ms) const;
  uint32_t maxDurationS() const { return max_duration_s_; }

 private:
  uint32_t max_duration_s_;
  bool on_ = false;
  uint32_t started_ms_ = 0;
  uint32_t duration_ms_ = 0;
};
