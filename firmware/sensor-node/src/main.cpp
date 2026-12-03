// Nodo sensor AvoNitor: mide suelo, aire y luz, publica por MQTT y riega cuando
// la API lo ordena. Ver README.md (configuración y desarrollo) y contracts/.
#include <Arduino.h>
#include <WiFi.h>

#include "actuators/relay.h"
#include "defaults.h"
#include "net/button_gesture.h"
#include "net/mqtt_link.h"
#include "net/node_config.h"
#include "net/provisioning.h"
#include "net/telemetry_buffer.h"
#include "net/telemetry_message.h"
#include "net/utc_clock.h"
#include "pins.h"
#include "sensors/air.h"
#include "sensors/light.h"
#include "sensors/soil.h"
#include "ui/status_led.h"

namespace {

Relay relay(PIN_RELAY, RELAY_ACTIVE_LOW, IRRIGATION_MAX_DURATION_S);
SoilSensor soil(PIN_SOIL_ADC, SOIL_ADC_DRY, SOIL_ADC_WET, SOIL_SAMPLES);
AirSensor air(PIN_AIR_DHT, AIR_DHT_TYPE);
LightSensor light(PIN_LIGHT_DO, LIGHT_DO_ACTIVE_LOW);
StatusLed led(PIN_STATUS_LED);
ButtonGestureDetector boot_button(BUTTON_PORTAL_HOLD_MS, BUTTON_FACTORY_RESET_HOLD_MS);
Provisioning provisioning;
MqttLink mqtt;
NodeConfig config;
// Certificado de la CA del broker: WiFiClientSecure guarda el puntero, así que vive
// aquí, fuera de la pila, mientras el nodo esté encendido.
char ca_cert[kCaCertMaxLen + 1] = "";

UtcClock utc_clock;
// Global, no en la pila: ocupa ~4 KB (TelemetryBuffer::kCapacity lecturas).
TelemetryBuffer telemetry_queue;

uint32_t last_reading_ms = 0;
bool first_reading = true;
// Contador de telemetry.v2: vuelve a 0 al reiniciar el nodo. Un salto avisa al
// servidor que se perdieron lecturas (cola llena).
uint32_t telemetry_seq = 0;
uint32_t next_publish_ms = 0;

void onIrrigationCommand(const char* payload, size_t length) {
  // TODO(hub: Enviar la telemetría y recibir órdenes de riego): validar el
  // payload contra irrigation-command.v1 (ArduinoJson, sin confiar en nada),
  // llamar a relay.start(duration_s) o relay.stop() y publicar el ack con
  // mqtt.publishIrrigationAck() (accepted / rejected con el motivo de
  // RelayStartResult / completed cuando relay.update() devuelva true).
  (void)payload;
  Serial.printf("[cmd] orden de riego recibida (%u bytes), todavía sin procesar\n",
                static_cast<unsigned>(length));
}

// Mide y deja la lectura en la cola; publishPendingTelemetry() la envía.
void readAndQueue(uint32_t now_ms) {
  const SoilReading soil_reading = soil.read();
  const AirReading air_reading = air.read();
  const bool light_detected = light.read();

  // TODO(hub: Leer los sensores y controlar el relé en el ESP32): descartar o
  // marcar las lecturas inválidas (RF-21) antes de entregarlas.
  Serial.printf("[sensores] suelo %.1f %% (ADC %u) · aire %.1f °C %.1f %% · luz %s\n",
                soil_reading.moisture_pct, soil_reading.adc_raw, air_reading.temperature_c,
                air_reading.humidity_pct, light_detected ? "sí" : "no");

  const bool wifi_up = WiFi.status() == WL_CONNECTED;
  const QueuedReading item{
      now_ms,
      TelemetryReading{
          telemetry_seq++,
          soil_reading.valid,
          soil_reading.adc_raw,
          soil_reading.moisture_pct,
          air_reading.valid,
          air_reading.temperature_c,
          air_reading.humidity_pct,
          light_detected,
          wifi_up,
          static_cast<int8_t>(wifi_up ? WiFi.RSSI() : 0),
      },
      0,  // Sin hora todavía: se fija en el primer intento de publicarla.
  };
  // El sensor respondió pero con un valor que el contrato no admite: no se manda.
  if (soil_reading.valid && !readingSoilOk(item.reading)) {
    Serial.printf("[telemetría] suelo fuera del rango del contrato (%.1f %%): no se envía\n",
                  soil_reading.moisture_pct);
  }
  if (air_reading.valid && !readingAirOk(item.reading)) {
    Serial.printf("[telemetría] aire fuera del rango del contrato (%.1f °C, %.1f %%): no se envía\n",
                  air_reading.temperature_c, air_reading.humidity_pct);
  }
  if (!telemetry_queue.push(item)) {
    Serial.printf("[telemetría] cola llena (%u): se descartó la lectura más vieja\n",
                  static_cast<unsigned>(TelemetryBuffer::kCapacity));
  }
}

// Publica la lectura más vieja de la cola si hay broker y hora. Una por vuelta
// del bucle: cada publicación con QoS 1 espera la confirmación del broker y
// vaciar 120 de golpe frenaría el relé y el botón.
void publishPendingTelemetry(uint32_t now_ms) {
  if (telemetry_queue.empty() || !mqtt.connected()) return;
  if (static_cast<int32_t>(now_ms - next_publish_ms) < 0) return;
  uint32_t now_epoch_s = 0;
  if (!utc_clock.now(&now_epoch_s)) return;

  const QueuedReading* item = telemetry_queue.front();
  char json[kTelemetryJsonMaxLen];
  const uint32_t epoch_s = telemetry_queue.frontEpochS(now_epoch_s, now_ms);
  if (formatTelemetryJson(config.node_id, epoch_s, item->reading, json, sizeof(json)) == 0) {
    // No pasa con un node_id válido; si pasa, se descarta para no trabar la cola.
    Serial.printf("[telemetría] ERROR: la lectura %lu no cupo en el mensaje; se descarta\n",
                  static_cast<unsigned long>(item->reading.seq));
    telemetry_queue.pop();
    return;
  }
  if (!mqtt.publishTelemetry(json)) {
    Serial.printf("[telemetría] no se pudo publicar la lectura %lu; queda en la cola (%u)\n",
                  static_cast<unsigned long>(item->reading.seq),
                  static_cast<unsigned>(telemetry_queue.size()));
    next_publish_ms = now_ms + TELEMETRY_RETRY_MS;
    return;
  }
  telemetry_queue.pop();
}

void handleBootButton(uint32_t now_ms) {
  const ButtonGesture gesture = boot_button.update(digitalRead(PIN_BOOT_BUTTON) == LOW, now_ms);
  if (gesture == ButtonGesture::FactoryReset) {
    relay.emergencyStop();
    provisioning.factoryResetAndRestart();
  }
  if (gesture == ButtonGesture::OpenPortal && !provisioning.portalActive()) {
    relay.emergencyStop();
    provisioning.restartIntoPortal();
  }
}

LedPattern ledPattern(uint32_t now_ms) {
  switch (boot_button.pending(now_ms)) {
    case ButtonGesture::FactoryReset:
      return LedPattern::Flicker;
    case ButtonGesture::OpenPortal:
      return LedPattern::SlowBlink;
    default:
      break;
  }
  if (provisioning.portalActive()) return LedPattern::SlowBlink;
  return mqtt.connected() ? LedPattern::Solid : LedPattern::FastBlink;
}

}  // namespace

void setup() {
  // 1) Relé en reposo ANTES que todo lo demás (salvaguarda del riego).
  relay.begin();

  // 2) Monitor serie e indicadores.
  Serial.begin(SERIAL_BAUD);
  Serial.printf("\n[avonitor] nodo sensor %s\n", FIRMWARE_VERSION);
  led.begin();
  pinMode(PIN_BOOT_BUTTON, INPUT_PULLUP);

  // 3) Configuración guardada en la NVS.
  const bool config_complete = provisioning.load(config);
  const bool wifi_saved = provisioning.hasWifiCredentials();

  // 4) Portal: solo sin configuración o si se pidió con el botón BOOT.
  if (provisioning.consumePortalRequest() || !config_complete || !wifi_saved) {
    provisioning.startPortal(config);
    return;
  }

  // 5) Sensores, red y MQTT. Si el Wi-Fi no conecta, NO se abre el portal solo:
  // así nadie puede forzarlo tumbando la red; se reabre con BOOT.
  soil.begin();
  air.begin();
  light.begin();
  Serial.printf("[avonitor] finca «%s», nodo «%s»\n", config.farm_id, config.node_id);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin();
  if (usesTls(config)) provisioning.loadCaCert(ca_cert, sizeof(ca_cert));
  if (!mqtt.begin(config, &onIrrigationCommand, ca_cert)) {
    Serial.println(F("[avonitor] ERROR: la configuración guardada no sirve; mantén BOOT 5 s para corregirla"));
  }
}

// 6) Bucle sin bloqueos largos: todo se decide por millis().
void loop() {
  const uint32_t now_ms = millis();
  relay.update();
  handleBootButton(now_ms);
  led.set(ledPattern(now_ms));
  led.update(now_ms);

  if (provisioning.portalActive()) {
    provisioning.processPortal();
    return;
  }

  mqtt.loop(now_ms);
  // Salvaguarda: sin conexión con el broker no llega la orden de apagado, así
  // que el riego en curso se corta (AGENTS.md, ADR 0007).
  if (relay.isOn() && !mqtt.connected()) relay.emergencyStop();
  utc_clock.update();

  if (first_reading || now_ms - last_reading_ms >= READ_INTERVAL_MS) {
    first_reading = false;
    last_reading_ms = now_ms;
    readAndQueue(now_ms);
  }
  publishPendingTelemetry(now_ms);
}
