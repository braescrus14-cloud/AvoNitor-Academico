// Gestos del botón BOOT sin hardware (se prueban en el PC). Se decide al
// SOLTAR, para que la persona vea en el LED cuál gesto lleva y suelte a tiempo.
#pragma once

#include <stdint.h>

enum class ButtonGesture : uint8_t { None, OpenPortal, FactoryReset };

class ButtonGestureDetector {
 public:
  ButtonGestureDetector(uint32_t portal_hold_ms, uint32_t reset_hold_ms)
      : portal_hold_ms_(portal_hold_ms), reset_hold_ms_(reset_hold_ms) {}

  // Llamar en cada vuelta del bucle con el estado del botón.
  ButtonGesture update(bool pressed, uint32_t now_ms);

  // Gesto que se haría si se soltara ahora (para el LED).
  ButtonGesture pending(uint32_t now_ms) const;

 private:
  ButtonGesture classify(uint32_t held_ms) const;

  uint32_t portal_hold_ms_;
  uint32_t reset_hold_ms_;
  bool pressed_ = false;
  uint32_t pressed_since_ms_ = 0;
};
