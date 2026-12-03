// Pines del nodo sensor (ESP32 DevKit V1). Circuito y certeza de cada dato en
// docs/hardware/README.md: si cambias un pin aquí, cámbialo también allá.
#pragma once

#include <stdint.h>

// YL-100 (salida analógica AO). Va en ADC1 porque ADC2 no se puede leer con el
// Wi-Fi encendido; GPIO34 es solo entrada y no tiene resistencias internas.
constexpr uint8_t PIN_SOIL_ADC = 34;

// DHT22 (DATA), con pull-up de 4,7 kΩ a 3,3 V.
constexpr uint8_t PIN_AIR_DHT = 4;
// Modelo del sensor de aire: 22 = DHT22; 11 = DHT11 (alternativa del inventario
// en el mismo pin, con menos rango y precisión).
constexpr uint8_t AIR_DHT_TYPE = 22;

// Módulo LDR, solo la salida digital DO: LOW = hay luz (umbral con el
// potenciómetro del módulo). La salida AO no se conecta.
constexpr uint8_t PIN_LIGHT_DO = 16;
constexpr bool LIGHT_DO_ACTIVE_LOW = true;

// Entrada IN del módulo relé que enciende la bomba.
constexpr uint8_t PIN_RELAY = 26;

// Nivel de activación del módulo relé [POR CONFIRMAR]. Compruébalo con el
// procedimiento «Arranque seguro del relé» de docs/hardware/README.md (multímetro
// y un LED en los contactos, SIN la bomba conectada):
//   - Si el relé hace clic al unir IN a GND, es activo en bajo: deja `true`
//     (reposo = HIGH, pull-up de 10 kΩ a 3,3 V en GPIO26).
//   - Si hace clic al unir IN a 3,3 V, es activo en alto: cambia a `false`
//     (reposo = LOW, pull-down de 10 kΩ a GND en GPIO26).
// Se deja `true` porque es lo más común en los módulos con optoacoplador; un
// valor equivocado deja la bomba ENCENDIDA en reposo, así que verifícalo antes.
constexpr bool RELAY_ACTIVE_LOW = true;

// Botón BOOT de la placa (GPIO0, LOW al presionarlo). Mantenerlo presionado
// mientras el nodo funciona abre el portal (5 s) o borra la configuración (10 s).
// Presionarlo MIENTRAS se enchufa pone al ESP32 en modo de carga de firmware: por
// eso el gesto se hace con el nodo ya encendido.
constexpr uint8_t PIN_BOOT_BUTTON = 0;

// LED azul de la placa DevKit V1. Le dice a la persona en qué estado está el nodo
// (ver README). GPIO2 es un pin de arranque, pero usarlo como salida después de
// arrancar no afecta.
constexpr uint8_t PIN_STATUS_LED = 2;
