// Lecturas que esperan a publicarse (RNF-13: hasta 120, ~2 h a una por minuto,
// sin conexión). Cola circular de tamaño fijo, sin memoria dinámica ni Arduino,
// para probarla en el PC. Guarda la lectura y no el JSON: 120 lecturas ocupan
// ~4 KB de RAM; 120 JSON ocuparían ~38 KB.
#pragma once

#include <stddef.h>
#include <stdint.h>

#include "telemetry_message.h"

// Lectura en cola con el millis() del momento en que se midió: la hora UTC se
// calcula al publicar, así sirven también las lecturas tomadas antes de que el
// NTP pusiera el reloj en hora. `epoch_s` guarda esa hora desde el primer intento
// (0 = todavía sin hora): un reintento debe mandar el mismo `ts`, o el servidor no
// lo reconoce como reenvío y guarda la lectura dos veces (pasó el 25-11 con
// `seq` 101 de `nodo-esp32-001`: el reintento salió 2 s corrido).
struct QueuedReading {
  uint32_t taken_ms;
  TelemetryReading reading;
  uint32_t epoch_s;
};

class TelemetryBuffer {
 public:
  static constexpr size_t kCapacity = 120;

  // Agrega al final. Con la cola llena descarta la MÁS VIEJA y devuelve false:
  // para decidir el riego sirve más la lectura reciente. El hueco se nota en `seq`.
  bool push(const QueuedReading& item);

  // La más vieja sin quitarla, o nullptr si no hay ninguna.
  const QueuedReading* front() const;

  // Hora UTC de la más vieja: la calcula en el primer intento con
  // `readingEpochS` y después devuelve siempre la misma. 0 si la cola está vacía.
  uint32_t frontEpochS(uint32_t now_epoch_s, uint32_t now_ms);

  // Quita la más vieja (después de publicarla).
  void pop();

  size_t size() const { return count_; }
  bool empty() const { return count_ == 0; }

 private:
  QueuedReading items_[kCapacity] = {};
  size_t head_ = 0;  // Índice de la más vieja.
  size_t count_ = 0;
};

// Segundos UTC en que se midió una lectura de hace (now_ms - taken_ms) ms, si
// ahora son `now_epoch_s`. La resta en uint32_t sigue bien cuando millis() da la
// vuelta (cada ~49 días).
uint32_t readingEpochS(uint32_t now_epoch_s, uint32_t now_ms, uint32_t taken_ms);
