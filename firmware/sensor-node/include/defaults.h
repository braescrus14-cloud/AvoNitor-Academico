// Valores por defecto del nodo. SOLO valores que no son secretos: la red Wi-Fi,
// el broker, sus credenciales y los ids de finca y nodo se escriben en el portal
// de configuración y se guardan en la memoria del nodo (NVS), nunca aquí.
#pragma once

#include <stdint.h>

constexpr const char* FIRMWARE_VERSION = "0.1.0";
constexpr uint32_t SERIAL_BAUD = 115200;

// Una lectura por minuto (RNF-11, CU-04).
constexpr uint32_t READ_INTERVAL_MS = 60UL * 1000UL;

// Tiempo máximo de un riego: 60 min (RF-16, RNF-14 y `duration_s` máximo de
// contracts/schemas/irrigation-command.v1.json). Bajarlo es seguro; subirlo
// exige aprobación de la coordinación (salvaguardas de AGENTS.md).
constexpr uint32_t IRRIGATION_MAX_DURATION_S = 3600;

// Calibración del YL-100 medida en el nodo real con el prototipo v1.5 [MEDIDO]:
// ADC con la sonda al aire (seco) y sumergida en agua (húmedo). ADC de 12 bits.
constexpr uint16_t SOIL_ADC_DRY = 4095;
constexpr uint16_t SOIL_ADC_WET = 1639;
constexpr uint16_t SOIL_ADC_MAX = 4095;
// El prototipo v1.5 promedia 15 muestras para quitar el ruido del ADC.
constexpr uint8_t SOIL_SAMPLES = 15;

// Broker MQTT. 1883 sin cifrar en la red local; 8883 activa TLS (broker gestionado,
// ADR 0011), que exige el certificado de la CA cargado en el portal.
constexpr uint16_t MQTT_DEFAULT_PORT = 1883;
constexpr uint16_t MQTT_TLS_PORT = 8883;
constexpr uint16_t MQTT_KEEPALIVE_S = 30;
// Tope de cada operación de red del cliente MQTT. Con QoS 1, publicar espera el PUBACK del
// broker; si no llega a tiempo, arduino-mqtt 2.5.3 cierra la conexión (MQTTClient::publish
// llama a close()) y el broker publica el Last Will. Con 2 s, el 25 y 26-11 el nodo real se
// «desconectó» 4 veces en una noche por un PUBACK lento sobre TLS hasta EMQX (us-east-1):
// cada vez dejó una lectura repetida y, regando, habría cortado el riego. 8 s da margen y
// sigue muy por debajo del keepalive (30 s). El corte del relé a los duration_s no depende
// de esto: lo hace un esp_timer (src/actuators/relay.cpp), aunque el bucle esté esperando.
constexpr uint32_t MQTT_TIMEOUT_MS = 8000;
// Cabe un telemetry.v2 completo (~350 bytes) o una orden de riego.
constexpr uint16_t MQTT_BUFFER_BYTES = 512;
// Reintentos con espera exponencial: 1 s, 2 s, 4 s… hasta 60 s.
constexpr uint32_t MQTT_RETRY_BASE_MS = 1000;
constexpr uint32_t MQTT_RETRY_MAX_MS = 60UL * 1000UL;

// Hora UTC para el `ts` de telemetry.v2. La red de la finca debe dejar salir el
// NTP (UDP 123). Mientras el reloj no esté en hora las lecturas esperan en la cola.
constexpr const char* NTP_SERVER_PRIMARY = "pool.ntp.org";
constexpr const char* NTP_SERVER_SECONDARY = "time.google.com";
// Una hora anterior al 2024-01-01 00:00 UTC es el reloj sin sincronizar (arranca
// en 1970), no una medida real.
constexpr uint32_t CLOCK_VALID_AFTER_EPOCH_S = 1704067200UL;
// Si una publicación falla con el broker conectado, se reintenta después de
// esta espera para no frenar el bucle reintentando en cada vuelta.
constexpr uint32_t TELEMETRY_RETRY_MS = 5UL * 1000UL;

// Portal de configuración: se cierra solo a los 5 min y el nodo sigue con lo
// que tenía guardado.
constexpr uint32_t PORTAL_TIMEOUT_S = 5 * 60;
// Nombre de la red del portal: «AvoNitor-XXXX» con los últimos dígitos del MAC.
constexpr const char* PORTAL_AP_PREFIX = "AvoNitor-";

// Gestos del botón BOOT con el nodo encendido.
constexpr uint32_t BUTTON_PORTAL_HOLD_MS = 5UL * 1000UL;
constexpr uint32_t BUTTON_FACTORY_RESET_HOLD_MS = 10UL * 1000UL;
