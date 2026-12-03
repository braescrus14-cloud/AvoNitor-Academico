#include "relay.h"

#include <Arduino.h>
#include <driver/gpio.h>

Relay::Relay(uint8_t pin, bool active_low, uint32_t max_duration_s)
    : pin_(pin), active_low_(active_low), guard_(max_duration_s) {}

void Relay::begin() {
  // gpio_set_level fija el nivel de salida aunque el pin todavía no sea salida;
  // digitalWrite no sirve aquí porque el núcleo Arduino ignora pines que aún no
  // configuró. Así, al habilitar la salida, el primer nivel ya es el de reposo.
  gpio_set_level(static_cast<gpio_num_t>(pin_), active_low_ ? 1 : 0);
  pinMode(pin_, OUTPUT);
  writeIdle();

  // Segundo corte, independiente de loop(): un temporizador del ESP32 apaga el
  // relé al cumplirse la duración aunque el bucle esté bloqueado (p. ej.
  // esperando al broker). RNF-14: no hay temporizador por hardware.
  const esp_timer_create_args_t args = {
      .callback = &Relay::onTimerExpired,
      .arg = this,
      .dispatch_method = ESP_TIMER_TASK,
      .name = "relay_cutoff",
      .skip_unhandled_events = true,
  };
  if (esp_timer_create(&args, &timer_) != ESP_OK) {
    timer_ = nullptr;
    Serial.println(F("[relay] ERROR: no se creó el temporizador de corte; solo se usará el del bucle"));
  }
}

RelayStartResult Relay::start(uint32_t duration_s) {
  const RelayStartResult result = guard_.start(duration_s, millis());
  if (result != RelayStartResult::Started) return result;
  if (timer_ != nullptr) {
    esp_timer_stop(timer_);  // Puede no estar corriendo; el error se ignora a propósito.
    esp_timer_start_once(timer_, static_cast<uint64_t>(duration_s) * 1000000ULL);
  }
  writeActive();
  Serial.printf("[relay] riego encendido por %lu s\n", static_cast<unsigned long>(duration_s));
  return result;
}

void Relay::stop() {
  if (timer_ != nullptr) esp_timer_stop(timer_);
  writeIdle();
  if (guard_.isOn()) Serial.println(F("[relay] riego apagado"));
  guard_.stop();
}

void Relay::emergencyStop() {
  writeIdle();
  if (timer_ != nullptr) esp_timer_stop(timer_);
  if (guard_.isOn()) Serial.println(F("[relay] PARADA DE EMERGENCIA"));
  guard_.stop();
}

bool Relay::update() {
  if (!guard_.expired(millis())) return false;
  Serial.println(F("[relay] se cumplió la duración: apagado automático"));
  stop();
  return true;
}

uint32_t Relay::remainingMs() const { return guard_.remainingMs(millis()); }

void Relay::writeIdle() { gpio_set_level(static_cast<gpio_num_t>(pin_), active_low_ ? 1 : 0); }

void Relay::writeActive() { gpio_set_level(static_cast<gpio_num_t>(pin_), active_low_ ? 0 : 1); }

void Relay::onTimerExpired(void* arg) {
  // Corre en la tarea de esp_timer: solo se baja el pin. El estado lo pone al
  // día update() en la siguiente vuelta del bucle.
  static_cast<Relay*>(arg)->writeIdle();
}
