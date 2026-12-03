// Modo recolección (env collector): mide suelo, aire y luz con el MISMO código y
// la MISMA calibración del firmware oficial y manda cada lectura por el puerto
// USB como una línea CSV (collector_format.h). Sirve para juntar datos reales
// para entrenar el modelo sin Wi-Fi ni broker (por ejemplo, en el laboratorio).
//
// Sin Wi-Fi, MQTT ni portal: no hace falta configurar nada. La hora la pone el
// PC al recibir cada línea, porque sin red el ESP32 no tiene reloj.
//
// El relé NO se toca: GPIO26 queda como entrada, igual que con el prototipo
// v1.5 que ya corrió en este nodo. Configurarlo exigiría el nivel de activación
// (RELAY_ACTIVE_LOW), que sigue [POR CONFIRMAR], y un valor equivocado dejaría
// la bomba encendida. Igual conviene desconectar la bomba mientras se recolecta.
#include <Arduino.h>

#include "collector/collector_format.h"
#include "defaults.h"
#include "pins.h"
#include "sensors/air.h"
#include "sensors/light.h"
#include "sensors/soil.h"
#include "ui/status_led.h"

// Intervalo del modo recolección. Por defecto el mismo del firmware oficial; el
// env collector lo baja con -DCOLLECTOR_READ_INTERVAL_MS (platformio.ini) para
// juntar muchas lecturas en una tanda corta. La cabecera lo informa (interval_s).
#ifndef COLLECTOR_READ_INTERVAL_MS
#define COLLECTOR_READ_INTERVAL_MS READ_INTERVAL_MS
#endif

namespace {

constexpr uint32_t COLLECTOR_INTERVAL_MS = COLLECTOR_READ_INTERVAL_MS;

// Espera antes de la primera lectura: el DHT22 necesita ~2 s tras encenderse.
constexpr uint32_t FIRST_READING_DELAY_MS = 2500;
// Cabe de sobra la línea más larga: «R,4294967295,4294967295,4095,100.0,-40.0,100.0,1».
constexpr size_t LINE_BUFFER_BYTES = 96;

SoilSensor soil(PIN_SOIL_ADC, SOIL_ADC_DRY, SOIL_ADC_WET, SOIL_SAMPLES);
AirSensor air(PIN_AIR_DHT, AIR_DHT_TYPE);
LightSensor light(PIN_LIGHT_DO, LIGHT_DO_ACTIVE_LOW);
StatusLed led(PIN_STATUS_LED);

uint32_t seq = 0;
uint32_t last_reading_ms = 0;
bool first_reading = true;

// Cabecera que el PC guarda junto al dataset: con ella se sabe con qué
// calibración y cada cuánto se midió.
void printHeader() {
  Serial.printf("# avonitor-collector firmware=%s format=%u interval_s=%lu\n", FIRMWARE_VERSION,
                COLLECTOR_FORMAT_VERSION, static_cast<unsigned long>(COLLECTOR_INTERVAL_MS / 1000UL));
  Serial.printf("# soil_sensor=yl100 soil_adc_dry=%u soil_adc_wet=%u soil_samples=%u air_sensor=%s\n",
                SOIL_ADC_DRY, SOIL_ADC_WET, SOIL_SAMPLES, AIR_DHT_TYPE == 22 ? "dht22" : "dht11");
  Serial.println(F("# columns=R,seq,uptime_ms,soil_adc_raw,soil_moisture_pct,air_temperature_c,"
                   "air_humidity_pct,light_detected"));
}

void readAndPrint(uint32_t now_ms) {
  const SoilReading soil_reading = soil.read();
  const AirReading air_reading = air.read();
  const CollectorReading reading{
      seq++,
      now_ms,
      soil_reading.valid,
      soil_reading.adc_raw,
      soil_reading.moisture_pct,
      air_reading.valid,
      air_reading.temperature_c,
      air_reading.humidity_pct,
      light.read(),
  };
  char line[LINE_BUFFER_BYTES];
  if (formatCollectorLine(reading, line, sizeof(line)) == 0) {
    Serial.printf("# error: la lectura %lu no cupo en la línea\n",
                  static_cast<unsigned long>(reading.seq));
    return;
  }
  Serial.println(line);
}

}  // namespace

void setup() {
  Serial.begin(SERIAL_BAUD);
  led.begin();
  led.set(LedPattern::Solid);
  soil.begin();
  air.begin();
  light.begin();
  printHeader();
}

void loop() {
  const uint32_t now_ms = millis();
  led.update(now_ms);
  const bool due = first_reading ? now_ms >= FIRST_READING_DELAY_MS
                                 : now_ms - last_reading_ms >= COLLECTOR_INTERVAL_MS;
  if (!due) return;
  first_reading = false;
  last_reading_ms = now_ms;
  readAndPrint(now_ms);
  // Si el PC se conecta tarde (o se reinicia el registro), igual sabe con qué
  // calibración se mide: la cabecera se repite cada 60 lecturas (~5 min a 5 s).
  if (seq % 60 == 0) printHeader();
}
