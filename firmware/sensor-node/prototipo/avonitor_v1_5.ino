
/*
 * ==========================================
 *          AVONITOR - SISTEMA IoT
 *        Monitoreo y Autoriego v1.5
 * ==========================================
 */

#include <Arduino.h>
#include <DHT.h>
#include <math.h>

// ==========================================
// 1. PINES
// ==========================================

#define DHT_PIN   4
#define LDR_PIN   16
#define SUELO_PIN 34

#define DHT_TIPO DHT22

DHT dht(DHT_PIN, DHT_TIPO);

// ==========================================
// 2. CALIBRACION YL-100
// ==========================================

const int ADC_SECO = 4095;
const int ADC_HUMEDO = 1639;

// ==========================================
// 3. CONFIGURACION AUTORIEGO
// ==========================================

// Umbrales experimentales
const float HUMEDAD_MINIMA = 30.0;
const float HUMEDAD_MAXIMA = 85.0;

// Estado inicial del autoriego
bool autoriegoActivo = false;

// Control de lecturas consecutivas
const int LECTURAS_CONFIRMACION = 3;

int contadorSeco = 0;
int contadorHumedo = 0;

// Tiempo entre mediciones
const unsigned long INTERVALO = 2500;

// ==========================================
// 4. LECTURA DEL SUELO
// ==========================================

int leerSuelo() {

  long suma = 0;
  const int muestras = 15;

  for (int i = 0; i < muestras; i++) {
    suma += analogRead(SUELO_PIN);
    delay(10);
  }

  return (int)(suma / muestras);
}

// ==========================================
// 5. CALCULO DEL INDICE DE HUMEDAD
// ==========================================

float calcularHumedad(int adc) {

  float humedad =
    (float)(ADC_SECO - adc) * 100.0f /
    (float)(ADC_SECO - ADC_HUMEDO);

  return constrain(humedad, 0.0f, 100.0f);
}

// ==========================================
// 6. CONTROL DE AUTORIEGO
// ==========================================

void controlarAutoriego(float humedad) {

  if (!autoriegoActivo) {

    // Comprobar suelo seco
    if (humedad <= HUMEDAD_MINIMA) {
      contadorSeco++;
    } else {
      contadorSeco = 0;
    }

    // Activar tras 3 lecturas consecutivas
    if (contadorSeco >= LECTURAS_CONFIRMACION) {

      autoriegoActivo = true;
      contadorSeco = 0;
      contadorHumedo = 0;

      Serial.println();
      Serial.println(">>> AUTORIEGO ACTIVADO <<<");
      Serial.println("Motivo: Humedad baja");
    }

  } else {

    // Comprobar suelo humedo
    if (humedad >= HUMEDAD_MAXIMA) {
      contadorHumedo++;
    } else {
      contadorHumedo = 0;
    }

    // Desactivar tras 3 lecturas consecutivas
    if (contadorHumedo >= LECTURAS_CONFIRMACION) {

      autoriegoActivo = false;
      contadorHumedo = 0;
      contadorSeco = 0;

      Serial.println();
      Serial.println(">>> AUTORIEGO DESACTIVADO <<<");
      Serial.println("Motivo: Humedad recuperada");
    }
  }
}

// ==========================================
// 7. INICIALIZACION
// ==========================================

void setup() {

  Serial.begin(115200);
  delay(1500);

  dht.begin();

  pinMode(LDR_PIN, INPUT);
  pinMode(SUELO_PIN, INPUT);

  analogReadResolution(12);

  analogSetPinAttenuation(
    SUELO_PIN,
    ADC_11db
  );

  Serial.println();
  Serial.println("AVONITOR v1.5 - INICIADO");
  Serial.println("Autoriego: MODO SIMULACION");
}

// ==========================================
// 8. MONITOREO PRINCIPAL
// ==========================================

void loop() {

  // Lectura DHT22
  float temperatura = dht.readTemperature();
  float humedadAire = dht.readHumidity();

  // Lectura LDR
  int luz = digitalRead(LDR_PIN);

  // Lectura YL-100
  int adcSuelo = leerSuelo();

  float humedadSuelo = calcularHumedad(
    adcSuelo
  );

  // Actualizar estado del autoriego
  controlarAutoriego(humedadSuelo);

  // ========================================
  // MONITOR SERIAL
  // ========================================

  Serial.println();
  Serial.println("========== AVONITOR ==========");

  if (!isnan(temperatura) &&
      !isnan(humedadAire)) {

    Serial.printf(
      "Temperatura:       %.1f C\n",
      temperatura
    );

    Serial.printf(
      "Humedad ambiental: %.1f %%\n",
      humedadAire
    );

  } else {

    Serial.println(
      "DHT22: ERROR DE LECTURA"
    );
  }

  Serial.printf(
    "Iluminacion:       %s\n",
    luz == LOW ? "ILUMINADO" : "OSCURIDAD"
  );

  Serial.printf(
    "Humedad suelo:     %.1f %% (ADC: %d)\n",
    humedadSuelo,
    adcSuelo
  );

  Serial.printf(
    "Autoriego:         %s\n",
    autoriegoActivo ? "ACTIVADO" : "DESACTIVADO"
  );

  Serial.println("==============================");

  delay(INTERVALO);
}
