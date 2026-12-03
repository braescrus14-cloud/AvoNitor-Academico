// LED de la placa: la única forma en que una persona sin computador sabe qué
// está haciendo el nodo. Los patrones se explican en el README.
#pragma once

#include <stdint.h>

enum class LedPattern : uint8_t {
  Off,
  Solid,       // Conectado al broker y funcionando.
  SlowBlink,   // Portal abierto, o con BOOT presionado: «al soltar se abre el portal».
  FastBlink,   // Buscando el Wi-Fi o el broker.
  Flicker,     // Con BOOT presionado: «al soltar se borra la configuración».
};

class StatusLed {
 public:
  explicit StatusLed(uint8_t pin) : pin_(pin) {}
  void begin();
  void set(LedPattern pattern) { pattern_ = pattern; }
  // Llamar en cada vuelta del bucle; no bloquea.
  void update(uint32_t now_ms);

 private:
  uint8_t pin_;
  LedPattern pattern_ = LedPattern::Off;
};
