# Hardware del nodo sensor

Circuito del nodo de riego: un ESP32 que mide suelo, aire y luz, y acciona una mini bomba
con un relé. El firmware es C++ sobre Arduino ([ADR 0007](../arquitectura/decisiones/0007-firmware-en-cpp.md));
el prototipo v1.5 está en [`firmware/sensor-node/prototipo/`](../../firmware/sensor-node/prototipo/README.md).
Materiales, precios y tienda en [`materiales.md`](materiales.md).

Etiquetas de certeza: [MEDIDO] probado en el nodo real · [SIMULADO] probado en Wokwi ·
[POR CONFIRMAR] falta verificarlo.

## Diagrama

![Conexiones del nodo sensor](conexiones.png)

Fuente editable: [`conexiones.svg`](conexiones.svg) (el PNG se genera desde el SVG).

## Componentes

| Componente | Función | Alimentación |
|---|---|---|
| ESP32 DevKit V1 | Controlador, Wi-Fi | 5 V por `VIN` (regulador propio a 3,3 V) |
| YL-100 (sonda resistiva + módulo LM393) | Humedad del suelo, salida analógica `AO` | 3,3 V |
| Módulo LDR (solo `DO`) | Luz: hay luz o no (umbral con el potenciómetro del módulo) | 3,3 V |
| DHT22 | Temperatura y humedad del aire | 3,3 V, pull-up 4,7 kΩ en `DATA` |
| Módulo relé 1 canal, bobina de 5 V | Encender la bomba | 5 V de la rama de control |
| Mini bomba sumergible 5 V | Riego | 5 V por los contactos del relé |
| Fuente 5 V / 3 A | Única fuente del nodo en campo (no hay USB) | Red eléctrica |

No se usa BH1750. El DHT11 del inventario sirve como alternativa al DHT22 en el mismo pin,
cambiando `AIR_DHT_TYPE` en `firmware/sensor-node/include/pins.h` (rango y precisión menores). Disponibilidad del DHT22
[POR CONFIRMAR].

## Pines

| Señal | Pin ESP32 | Nota | Certeza |
|---|---|---|---|
| YL-100 `AO` | GPIO34 (ADC1_CH6) | Solo entrada. Calibración de partida `ADC_SECO = 4095`, `ADC_HUMEDO = 1639`; la de cada nodo la ajusta el servidor (ADR 0015) | [MEDIDO] |
| LDR `DO` | GPIO16 | `LOW` = iluminado, `HIGH` = oscuridad (umbral con el potenciómetro del módulo) | [MEDIDO] |
| DHT22 `DATA` | GPIO4 | Pull-up 4,7 kΩ a 3,3 V (muchos módulos ya la traen) | [MEDIDO] |
| Relé `IN` | GPIO26 | Pull-down 10 kΩ si el módulo es activo en alto; ver «Arranque seguro» | [POR CONFIRMAR] |

El YL-100 va en ADC1 porque ADC2 no se puede leer mientras el Wi-Fi está activo; GPIO34 no tiene
resistencias internas y el módulo ya entrega una salida con nivel. GPIO35 (ADC1_CH7) queda libre
para otro sensor analógico. La salida `AO` de la LDR no se conecta: la luz solo se lee como digital.

La luz se publica en `telemetry.v2` como `light_detected` (`true` = hay luz, es decir `DO` en
`LOW`): no hay lux ni ADC de la luz. El YL-100 se publica como `soil_moisture_pct` y su ADC crudo
`soil_adc_raw` (ver [`contracts/`](../../contracts/README.md)).

## Alimentación (una sola fuente de 5 V / 3 A)

```
jack DC ── fusible 1,5 A retardado ──┬── C 1000 µF/35 V a GND (bornes de la fuente)
                                     ├── rama de control: ESP32 VIN + VCC del relé
                                     └── COM del relé ─ NO ─ (+) bomba (−) ── GND de potencia
                                                        1N4004 en antiparalelo: cátodo al +
```

- La bomba **no se alimenta del ESP32**: sale de la fuente a través de los contactos del relé.
- GND común solo del lado de control (fuente, ESP32, sensores, bobina del relé). El lado de
  contactos del relé (COM/NO) queda aislado del ESP32.
- El diodo absorbe el pico de tensión del motor al apagarse; el condensador sostiene el
  arranque de la bomba para que el ESP32 no se reinicie.

| Carga | Régimen | Pico |
|---|---|---|
| Control (ESP32 con Wi-Fi + bobina del relé + sensores) | ≈ 0,33 A | ≈ 0,33 A |
| Bomba | 0,5 A | ~2 A durante ~50 ms al arrancar |
| **Total** | **0,83 A** | **2,33 A** |

Todo queda dentro de los 3 A de la fuente. El fusible retardado de 1,5 A no salta con el pico
de 50 ms y sí con un corto. Consumos [POR CONFIRMAR] con multímetro en serie (control solo,
bomba en régimen) y, si se puede, la curva del fusible frente al pico.

## Arranque seguro del relé

El relé debe arrancar apagado aunque el ESP32 esté reiniciando y GPIO26 flote. Depende del
nivel de activación del módulo [POR CONFIRMAR]:

| Módulo | Reposo seguro | Resistencia en GPIO26 |
|---|---|---|
| Activo en alto (transistor) | `LOW` | Pull-down 10 kΩ a GND |
| Activo en bajo (muchos con optoacoplador) | `HIGH` | Pull-up 10 kΩ a 3,3 V (no pull-down) |

Cómo comprobarlo **antes de conectar la bomba** (módulo alimentado a 5 V, sin carga en los
contactos):

1. Con `IN` al aire, mide con el multímetro entre `IN` y GND. Si marca ~5 V, el módulo tiene
   pull-up interno y casi seguro es activo en bajo.
2. Une `IN` a GND con un cable: si suena el clic y enciende su LED, es activo en bajo.
3. Une `IN` a 3,3 V: si suena el clic, es activo en alto. Para ver los contactos, pon un LED
   con resistencia de 330 Ω en serie entre 5 V y GND a través de COM/NO.
4. Si es activo en bajo y su `VCC` es 5 V, verifica que con `IN` a 3,3 V el relé quede
   apagado del todo; si no y el módulo trae puente `JD-VCC`, quítalo: `VCC` (optoacoplador) a
   3,3 V y `JD-VCC` (bobina) a 5 V.

En el firmware, el nivel de reposo se escribe **antes** de `pinMode(26, OUTPUT)`, se apaga el
relé al perder la conexión y nunca queda encendido más que el tiempo máximo de riego
(salvaguardas de `AGENTS.md`).

## Simulación

[Proyecto de Wokwi](https://wokwi.com/projects/480066176817788929): DHT22, LDR, un
potenciómetro en el lugar del YL-100, el relé y un LED en el lugar de la bomba; riega bajo
40 % de humedad y corta a los 10 s. El equipo reportó las pruebas P-01 a P-04 [SIMULADO].
Los umbrales de la simulación (40 %) y del prototipo (30 % / 85 %) son de prueba; los
agronómicos están en [`docs/agronomia/umbrales.md`](../agronomia/umbrales.md).

## Criterios de aceptación

| Criterio | Estado |
|---|---|
| La entrada analógica (YL-100) usa ADC1 (GPIO34) y lee con el Wi-Fi encendido | Cumple en el diseño; la lectura con Wi-Fi [POR CONFIRMAR] (v1.5 no usa Wi-Fi) |
| El relé arranca apagado al encender y al reiniciar (comprobado con LED, sin bomba) | [POR CONFIRMAR] (nivel de activación del módulo) |
| La bomba no se alimenta del ESP32, sino de la fuente de 5 V por los contactos del relé | Cumple en el diseño |
| El circuito está simulado | [SIMULADO] en Wokwi, pruebas P-01 a P-04 |
| Consumo total dentro de 3 A con la bomba arrancando | Calculado (2,33 A pico); [POR CONFIRMAR] con medición |
