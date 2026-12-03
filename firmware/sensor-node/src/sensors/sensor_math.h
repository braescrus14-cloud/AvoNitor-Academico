// Conversiones de los sensores sin hardware, para probarlas en el PC (env native).
#pragma once

#include <stddef.h>
#include <stdint.h>

// Humedad del suelo en % a partir del ADC del YL-100 (resistivo: más agua, menos
// ADC). Interpola entre la calibración seca y húmeda y recorta a 0-100. Devuelve
// NAN si la calibración no sirve (seco <= húmedo), para que nunca se publique un
// porcentaje inventado.
float soilMoisturePct(uint16_t adc, uint16_t adc_dry, uint16_t adc_wet);

// Promedio entero de `count` muestras del ADC; 0 si no hay muestras.
uint16_t averageSamples(const uint16_t* samples, size_t count);

// Salida digital DO del módulo LDR → hay luz. El módulo es activo en bajo
// (LOW = iluminado, docs/hardware/README.md).
bool lightDetected(bool do_level_high, bool active_low);
