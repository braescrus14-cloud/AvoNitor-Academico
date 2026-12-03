#include "light.h"

#include <Arduino.h>

#include "sensor_math.h"

// El módulo ya entrega el nivel con su comparador LM393: entrada sin pull interno.
void LightSensor::begin() { pinMode(pin_, INPUT); }

bool LightSensor::read() { return lightDetected(digitalRead(pin_) == HIGH, active_low_); }
