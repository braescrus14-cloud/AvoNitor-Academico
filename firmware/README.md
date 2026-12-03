# Firmware

Código que corre en los dispositivos de campo. Cada tipo de nodo tiene su carpeta:

| Carpeta | Dispositivo | Estado |
|---|---|---|
| [`sensor-node/`](sensor-node/) | ESP32 con sensores de suelo, clima y luz, más relé de riego | En desarrollo |

> El firmware se escribe en C++ (Arduino sobre ESP32) y se compila con **PlatformIO**: ver el
> [ADR 0007](../docs/arquitectura/decisiones/0007-firmware-en-cpp.md). El esqueleto anterior en
> MicroPython se retiró (queda en el historial de git). Cómo configurar un nodo desde el celular y
> cómo compilarlo: [`sensor-node/README.md`](sensor-node/README.md).

Nodos futuros (por ejemplo, una cámara ESP32-CAM para plagas o una trampa con conteo) se
agregan como carpetas hermanas y reutilizan los mismos contratos MQTT de `contracts/`.
