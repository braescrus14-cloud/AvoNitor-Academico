# Contratos

Fuente única de verdad de los mensajes que intercambian los componentes. Si firmware,
API, ML y web respetan estos contratos, cada quien puede trabajar en paralelo con datos
simulados sin esperar a los demás.

| Archivo | Qué define |
|---|---|
| [`mqtt-topics.md`](mqtt-topics.md) | Tópicos MQTT y quién publica o se suscribe |
| [`schemas/telemetry.v2.json`](schemas/telemetry.v2.json) | Lectura de sensores que envía un nodo (**vigente**) |
| [`schemas/telemetry.v1.json`](schemas/telemetry.v1.json) | Versión anterior de la telemetría (**obsoleta**, ver abajo) |
| [`schemas/irrigation-command.v1.json`](schemas/irrigation-command.v1.json) | Orden de riego que el ingestor publica a un nodo (la API solo la registra en el core) y su ack |
| [`schemas/node-status.v1.json`](schemas/node-status.v1.json) | Estado y latido del nodo |
| [`examples/`](examples/) | Mensajes de ejemplo válidos según la versión vigente de cada esquema (sirven para pruebas y simuladores) |

## Telemetría: v2 vigente, v1 obsoleta

`telemetry.v2` es la versión que publican los nodos. Cambia dos cosas respecto a v1:

- **Luz:** `illuminance_lux` se reemplaza por `light_detected` (booleano, `true` = hay luz). El
  módulo LDR del nodo solo entrega su salida digital `DO` (GPIO16, umbral fijado con el
  potenciómetro del módulo): dice si hay luz o no, no cuánta. No hay lux ni ADC de la luz.
- **Suelo:** se agrega `soil_adc_raw` (entero 0-4095, ADC crudo del YL-100) junto a
  `soil_moisture_pct`, para poder recalcular el % si cambia la calibración.

`telemetry.v1` queda **obsoleta** y no convive con v2 (excepción a la regla 1): ningún nodo ni
dato real la usó, porque el único nodo construido nunca pudo medir lux. Se conserva solo como
historial; nada nuevo debe escribirse contra ella. El ejemplo
[`examples/telemetry.json`](examples/telemetry.json) sigue la versión vigente (v2), igual que
los simuladores que lo publican (`infra/README.md`).

La API HTTP se documenta sola con OpenAPI en `http://localhost:8000/docs`.

## Reglas

1. **Nunca se rompe un contrato publicado.** Un cambio incompatible crea una versión
   nueva (`telemetry.v2.json`) y ambas conviven hasta que todos migren.
2. Agregar un campo **opcional** no es un cambio incompatible.
3. Todo cambio en esta carpeta necesita la aprobación de la coordinación y de un
   responsable de cada componente afectado.
4. Unidades en el Sistema Internacional y fechas en ISO 8601 UTC.
