# 0007 · Firmware del nodo en C++ (Arduino sobre ESP32)

**Estado:** aceptada · 2026-11-14 · reemplaza la fila *Firmware* del [ADR 0002](0002-stack-tecnologico.md)

## Contexto
El ADR 0002 eligió MicroPython para el firmware porque es el mismo lenguaje del backend.
Desde entonces el equipo de IoT armó y probó el nodo real con un firmware en C++ (framework
Arduino sobre ESP32, versión v1.5, guardada en
[`firmware/sensor-node/prototipo/`](../../../firmware/sensor-node/prototipo/README.md)), y la
simulación del nodo en Wokwi también está escrita en C++. Las bibliotecas que ya funcionaron
(`DHT.h` de Adafruit, `analogReadResolution`, `analogSetPinAttenuation`) son las del núcleo
Arduino-ESP32. Seguir con MicroPython obligaba a reescribir algo que ya mide bien y a
mantener dos versiones del mismo nodo.

## Decisión
- El firmware de `firmware/sensor-node` se escribe en **C++ con el framework Arduino sobre
  ESP32**.
- Los mensajes siguen siendo los de [`contracts/`](../../../contracts/README.md): el lenguaje del
  nodo no cambia lo que publica ni lo que escucha.
- Se mantienen las mismas reglas de organización: los drivers no conocen MQTT, los servicios
  no conocen pines, y las salvaguardas del riego (relé arranca apagado, nunca más de
  `duration_s`, se apaga si se pierde la conexión) no se negocian.

## Consecuencias
- El esqueleto en MicroPython de `firmware/sensor-node/src/` se retiró y lo reemplaza un
  esqueleto en C++ (queda en el historial de git). Las tarjetas «Leer los sensores y controlar
  el relé en el ESP32» y «Enviar la telemetría y recibir órdenes de riego» lo completan.
- Backend, ingestor, inferencia y ML siguen en Python; la frontera con el nodo es MQTT y no
  se mueve.
- **Actualización (2026-11-14):** la coordinación eligió **PlatformIO** como herramienta de
  compilación (versiones fijadas en `firmware/sensor-node/platformio.ini`, pruebas de la lógica
  en el PC con `pio test -e native`). El Wi-Fi y el broker se configuran desde un portal cautivo
  en el celular y se guardan en la NVS del ESP32, nunca en el repositorio (ver
  [`firmware/sensor-node/README.md`](../../../firmware/sensor-node/README.md)).
- Las reglas de `AGENTS.md` escritas para MicroPython (memoria limitada, sin dependencias
  pesadas) aplican igual al C++; su redacción la ajusta la coordinación.
