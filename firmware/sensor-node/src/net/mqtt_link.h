// Enlace MQTT del nodo (256dpi/MQTT): conecta con reintentos exponenciales,
// registra el Last Will en .../status y escucha .../cmd/irrigation. Los tópicos
// son los de contracts/mqtt-topics.md. No conoce pines ni sensores.
#pragma once

#include <MQTT.h>
#include <WiFiClient.h>
#include <stddef.h>
#include <stdint.h>

#include "mqtt_topics.h"
#include "node_config.h"

class WiFiClientSecure;

class MqttLink {
 public:
  // Recibe el cuerpo de una orden de .../cmd/irrigation (sin validar: no se
  // confía en ningún mensaje que llega por la red).
  using CommandHandler = void (*)(const char* payload, size_t length);

  MqttLink();

  // Prepara tópicos y cliente. Devuelve false si la configuración no sirve.
  // `ca_cert` es el PEM de la CA del broker (o "" sin TLS); WiFiClientSecure
  // guarda el puntero, así que tiene que vivir mientras viva el enlace.
  bool begin(const NodeConfig& config, CommandHandler on_command, const char* ca_cert);

  // Llamar en cada vuelta del bucle. Si no hay conexión y ya pasó la espera,
  // intenta conectarse una vez (cada intento tarda como máximo MQTT_TIMEOUT_MS
  // más la conexión TCP).
  void loop(uint32_t now_ms);

  bool connected() { return client_.connected(); }

  // Publica un telemetry.v2 ya armado en .../telemetry (QoS 1, no retenido).
  bool publishTelemetry(const char* json);

  // Publica la confirmación de una orden en .../cmd/irrigation/ack (QoS 1).
  bool publishIrrigationAck(const char* json);

 private:
  bool connectOnce();
  bool prepareTls(const char* ca_cert);
  static void onMessage(MQTTClient* client, char topic[], char bytes[], int length);

  const NodeConfig* config_ = nullptr;
  CommandHandler on_command_ = nullptr;
  WiFiClient plain_client_;
  WiFiClientSecure* tls_client_ = nullptr;  // Solo se crea con TLS: ahorra RAM.
  MQTTClient client_;
  bool tls_ready_ = false;
  uint8_t attempt_ = 0;
  uint32_t next_attempt_ms_ = 0;
  char topic_telemetry_[kTopicMaxLen];
  char topic_status_[kTopicMaxLen];
  char topic_cmd_[kTopicMaxLen];
  char topic_ack_[kTopicMaxLen];
};
