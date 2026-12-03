#include "button_gesture.h"

ButtonGesture ButtonGestureDetector::update(bool pressed, uint32_t now_ms) {
  if (pressed && !pressed_) {
    pressed_ = true;
    pressed_since_ms_ = now_ms;
    return ButtonGesture::None;
  }
  if (!pressed && pressed_) {
    pressed_ = false;
    return classify(now_ms - pressed_since_ms_);
  }
  return ButtonGesture::None;
}

ButtonGesture ButtonGestureDetector::pending(uint32_t now_ms) const {
  return pressed_ ? classify(now_ms - pressed_since_ms_) : ButtonGesture::None;
}

ButtonGesture ButtonGestureDetector::classify(uint32_t held_ms) const {
  if (held_ms >= reset_hold_ms_) return ButtonGesture::FactoryReset;
  if (held_ms >= portal_hold_ms_) return ButtonGesture::OpenPortal;
  return ButtonGesture::None;
}
