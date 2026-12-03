// Tópicos de contracts/mqtt-topics.md y espera entre reintentos, sin hardware
// (se prueban en el PC).
#pragma once

#include <stddef.h>
#include <stdint.h>

// Canales del nodo dentro de avonitor/v1/{farm}/{node}/{canal}.
constexpr const char* kChannelTelemetry = "telemetry";
constexpr const char* kChannelStatus = "status";
constexpr const char* kChannelIrrigationCmd = "cmd/irrigation";
constexpr const char* kChannelIrrigationAck = "cmd/irrigation/ack";

// avonitor/v1/finca-uts/nodo-01/cmd/irrigation/ack = 44 caracteres; con ids de
// 40 caracteres llega a 109.
constexpr size_t kTopicMaxLen = 128;

// Escribe avonitor/v1/{farm}/{node}/{channel} en `out`. Devuelve false si no
// cabe (nunca deja un tópico recortado).
bool buildTopic(char* out, size_t out_size, const char* farm_id, const char* node_id,
                const char* channel);

// Espera antes del reintento número `attempt` (0 = primero): base·2^attempt,
// con tope `max_ms`. `jitter_ms` (0..base) se suma para que varios nodos no se
// reconecten todos a la vez tras una caída del broker.
uint32_t retryDelayMs(uint8_t attempt, uint32_t base_ms, uint32_t max_ms, uint32_t jitter_ms);
