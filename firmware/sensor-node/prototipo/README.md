# Prototipo v1.5 (C++, Arduino sobre ESP32)

[`avonitor_v1_5.ino`](avonitor_v1_5.ino) es el firmware con el que el equipo probó el nodo real
[MEDIDO]. Se guarda como evidencia; el firmware definitivo se escribe en `src/` (ADR 0007).

**Qué hace:** lee el DHT22 (GPIO4), la salida digital de la LDR (GPIO16: `LOW` = iluminado) y el
YL-100 (GPIO34, promedio de 15 muestras) calibrado con `ADC_SECO = 4095` y `ADC_HUMEDO = 1639`.
Decide el autoriego con histéresis: se activa con humedad ≤ 30 % y se desactiva con ≥ 85 %,
cada cambio tras 3 lecturas seguidas (una cada 2,5 s). Está en **modo simulación**: no hay relé,
solo imprime el estado por el monitor serie (115200 baudios).

**Qué falta:** controlar el relé en GPIO26 con arranque seguro (nivel de reposo escrito antes de
`pinMode(OUTPUT)`) y un tiempo máximo de riego, y publicar por MQTT según `contracts/`
(`telemetry.v2`: la luz va como `light_detected`, sin lux ni ADC). Pines y circuito en
[`docs/hardware/`](../../../docs/hardware/README.md).
