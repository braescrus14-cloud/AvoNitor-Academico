#include "mqtt_link.h"

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_system.h>

#include "defaults.h"

namespace {
// node-status.v1: el Last Will lo publica el broker si el nodo se cae sin
// despedirse; el «online» se publica al conectar. Ambos retenidos.
constexpr const char* kStatusOffline = "{\"schema\":\"node-status.v1\",\"online\":false}";
constexpr uint8_t kMaxAttemptExponent = 16;
constexpr int kQos = 1;
}  // namespace

MqttLink::MqttLink() : client_(MQTT_BUFFER_BYTES) {}

bool MqttLink::begin(const NodeConfig& config, CommandHandler on_command, const char* ca_cert) {
  if (!isComplete(config)) return false;
  config_ = &config;
  on_command_ = on_command;

  const bool topics_ok =
      buildTopic(topic_telemetry_, sizeof(topic_telemetry_), config.farm_id, config.node_id, kChannelTelemetry) &&
      buildTopic(topic_status_, sizeof(topic_status_), config.farm_id, config.node_id, kChannelStatus) &&
      buildTopic(topic_cmd_, sizeof(topic_cmd_), config.farm_id, config.node_id, kChannelIrrigationCmd) &&
      buildTopic(topic_ack_, sizeof(topic_ack_), config.farm_id, config.node_id, kChannelIrrigationAck);
  if (!topics_ok) return false;

  if (usesTls(config)) {
    tls_ready_ = prepareTls(ca_cert);
    client_.begin(config.mqtt_host, config.mqtt_port, *tls_client_);
  } else {
    client_.begin(config.mqtt_host, config.mqtt_port, plain_client_);
  }
  client_.ref = this;
  client_.onMessageAdvanced(&MqttLink::onMessage);
  client_.setKeepAlive(MQTT_KEEPALIVE_S);
  client_.setTimeout(MQTT_TIMEOUT_MS);
  client_.setWill(topic_status_, kStatusOffline, true, kQos);
  return true;
}

bool MqttLink::prepareTls(const char* ca_cert) {
  tls_client_ = new WiFiClientSecure();
  // El certificado de la CA viene del portal y vive en la NVS (ADR 0011). Sin él,
  // el nodo NO se conecta por TLS: setInsecure() dejaría que cualquiera se hiciera
  // pasar por el broker y le diera órdenes de riego.
  if (ca_cert == nullptr || ca_cert[0] == '\0') {
    Serial.println(F("[mqtt] TLS pedido (puerto 8883) pero falta el certificado del servidor: sin conexión"));
    return false;
  }
  tls_client_->setCACert(ca_cert);
  return true;
}

void MqttLink::loop(uint32_t now_ms) {
  if (config_ == nullptr) return;
  if (client_.connected()) {
    client_.loop();
    return;
  }
  if (WiFi.status() != WL_CONNECTED) return;
  if (static_cast<int32_t>(now_ms - next_attempt_ms_) < 0) return;
  if (usesTls(*config_) && !tls_ready_) {
    next_attempt_ms_ = now_ms + MQTT_RETRY_MAX_MS;
    return;
  }

  if (connectOnce()) {
    attempt_ = 0;
    return;
  }
  const uint32_t jitter_ms = esp_random() % MQTT_RETRY_BASE_MS;
  const uint32_t wait_ms = retryDelayMs(attempt_, MQTT_RETRY_BASE_MS, MQTT_RETRY_MAX_MS, jitter_ms);
  if (attempt_ < kMaxAttemptExponent) ++attempt_;
  next_attempt_ms_ = millis() + wait_ms;
  Serial.printf("[mqtt] sin conexión con el broker (error %d); nuevo intento en %lu s\n",
                static_cast<int>(client_.lastError()), static_cast<unsigned long>(wait_ms / 1000));
}

bool MqttLink::connectOnce() {
  const char* user = config_->mqtt_user[0] != '\0' ? config_->mqtt_user : nullptr;
  const char* password = config_->mqtt_password[0] != '\0' ? config_->mqtt_password : nullptr;
  if (!client_.connect(config_->node_id, user, password)) return false;

  // TODO(hub: Enviar la telemetría y recibir órdenes de riego): completar el
  // estado con firmware_version, uptime_s, valve_open y ts (node-status.v1).
  char online[96];
  snprintf(online, sizeof(online), "{\"schema\":\"node-status.v1\",\"online\":true,\"firmware_version\":\"%s\"}",
           FIRMWARE_VERSION);
  client_.publish(topic_status_, online, true, kQos);
  if (!client_.subscribe(topic_cmd_, kQos)) {
    Serial.println(F("[mqtt] ERROR: no se pudo suscribir a las órdenes de riego; se reconecta"));
    client_.disconnect();
    return false;
  }
  Serial.println(F("[mqtt] conectado al broker"));
  return true;
}

bool MqttLink::publishTelemetry(const char* json) {
  return client_.connected() && client_.publish(topic_telemetry_, json, false, kQos);
}

bool MqttLink::publishIrrigationAck(const char* json) {
  return client_.connected() && client_.publish(topic_ack_, json, false, kQos);
}

void MqttLink::onMessage(MQTTClient* client, char topic[], char bytes[], int length) {
  auto* self = static_cast<MqttLink*>(client->ref);
  if (self == nullptr || self->on_command_ == nullptr || length < 0) return;
  // Solo se atiende el tópico de órdenes de este nodo.
  if (strcmp(topic, self->topic_cmd_) != 0) return;
  self->on_command_(bytes, static_cast<size_t>(length));
}
