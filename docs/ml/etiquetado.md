# Criterios de etiquetado del modelo de riego

Cómo se decide la etiqueta `irrigation_recommended` (1 = regar, 0 = no regar) con la que se
entrenan el Árbol de Decisión y el Random Forest (RF-11, CU-06). La regla sale de
[`docs/agronomia/umbrales.md`](../agronomia/umbrales.md), sección 4. Aquí se fija cómo se
aplica, qué pasa en los bordes y cómo se arma el dataset mientras no hay datos reales. Las
decisiones del 2026-11-18 y los documentos que se revisaron para tomarlas están en las
secciones 6 y 7.

- **Código:** `ml/src/avonitor_ml/tasks/irrigation/labeling.py` (regla),
  `synthetic.py` (generador) y `dataset.py` (arma y guarda el dataset).
- **Valores:** `ml/configs/irrigation.yaml`, secciones `labeling` y `synthetic`. Ningún
  umbral está escrito en el código.
- **Exploración:** `ml/notebooks/01-jc-etiquetado-riego.ipynb`.

> [!NOTE]
> **Dataset v2.** Esta regla es la del dataset v1 y hoy sirve de línea base (`rule_v1`). El modelo
> se entrena con la etiqueta de balance hídrico del simulador
> ([`simulacion.md`](simulacion.md), [ADR 0010](../arquitectura/decisiones/0010-modelo-riego-balance-hidrico.md)
> [PROPUESTO]): con la etiqueta de la regla, el modelo solo vuelve a encontrar sus umbrales.

## 1. Variables

El modelo recibe las seis variables de `features` en `irrigation.yaml`, las mismas que
`services/inference`. Cuatro deciden la etiqueta; las otras dos van al modelo, pero la regla
no las usa porque no hay fuente que las ligue al riego (umbrales.md 2.3 y 2.4).

| Variable | Origen | ¿Decide la etiqueta? |
|---|---|---|
| `soil_moisture_pct` | Nodo, `telemetry.v2` (YL-100) | Sí: R1 y R5 |
| `air_temperature_c` | Nodo, `telemetry.v2` (DHT22) | Sí: R4 |
| `precipitation_mm` | Open-Meteo, lluvia modelada de las últimas 24 h | Sí: R2 |
| `precipitation_probability_pct` | Open-Meteo, pronóstico | Sí: R3 |
| `air_humidity_pct` | Nodo, `telemetry.v2` (DHT22) | No |
| `light_detected` | Nodo, `telemetry.v2` (LDR digital, 0/1) | No |

## 2. Regla R1-R6

Las reglas se evalúan en orden y gana la primera que se cumple. Solo R6 da 1.

| Regla | Condición | Etiqueta | Umbral para entrenar (DHT22) | Fuente del umbral | Motivo para mostrar |
|---|---|---|---|---|---|
| R1 | `soil_moisture_pct >= soil_moisture_saturation_pct` | 0 | 90 % | umbrales.md 2.1 [PROVISIONAL] | Suelo saturado: regar ahogaría las raíces |
| R2 | `precipitation_mm >= rain_block_mm` | 0 | 15 mm en 24 h | umbrales.md 2.6 [PROVISIONAL] | Ya llovió lo suficiente en las últimas 24 h |
| R3 | `precipitation_probability_pct >= forecast_prob_block_pct` | 0 | 70 % | DEC-004 de `requisitos.md` | Probabilidad de lluvia de 70 % o más |
| R4 | `air_temperature_c <= cold_guard_c` | 0 | 4,5 °C | umbrales.md 2.2 | Riesgo de helada |
| R5 | `soil_moisture_pct > soil_moisture_trigger_pct` | 0 | 45 % | umbrales.md 2.1 [PROVISIONAL] | El suelo todavía tiene humedad suficiente |
| R6 | Ninguna de las anteriores | 1 | — | — | Suelo seco, sin lluvia y sin frío: regar |

**Guarda de frío.** Es el umbral de la variedad más el error del sensor de temperatura
(umbrales.md 2.2):
- **Umbral por variedad:** Hass 2,0 °C; Lorena y Criollo 4,0 °C.
- **Error del sensor:** más 0,5 °C con DHT22 o más 2,0 °C con DHT11.
- **Guarda resultante:** Hass 2,5 °C (DHT22) o 4,0 °C (DHT11); Lorena y Criollo 4,5 °C
  (DHT22) o 6,0 °C (DHT11).

**Para entrenar se usa la más alta**, porque hay un solo modelo para las tres variedades
(decisión del 2026-11-18, `LabelingThresholds.most_conservative`): 4,5 °C con DHT22. Los
demás umbrales son iguales para las tres, porque no hay fuente que las distinga.

## 3. Casos límite

Cada uno tiene su prueba en `ml/tests/tasks/irrigation/test_labeling.py`.

- **El valor exacto del umbral bloquea.** 90 % es saturación, 15 mm y 70 % bloquean, y
  4,5 °C es helada (guarda de entrenamiento con DHT22). En la recarga es al revés: 45 %
  todavía riega y 45,1 % no.
- **Prioridad.** Si se cumplen varias reglas, la etiqueta la da la primera. Un suelo al 95 %
  con 30 mm de lluvia queda en R1, no en R2.
- **El calor no bloquea.** A 34 °C con el suelo seco se riega (umbrales.md 2.2).
- **La humedad del aire y la luz no cambian la etiqueta.** El modelo puede usarlas, pero
  la regla no.
- **Hass entre 2,5 y 4,5 °C no riega.** Es el costo de un solo modelo con la guarda más alta.
  Con Hass, es una zona de frío en la que de todos modos conviene no regar.
- **Filas incompletas.** Si falta una de las cuatro variables, la fila no se etiqueta y el
  código lanza un error. El sistema tampoco riega con lecturas que faltan (RF-16, RF-21).
  Al pasar a datos reales, esas filas se descartan antes de etiquetar.
- **Variedad o sensor desconocidos:** error. Solo hay umbrales para `hass`, `lorena` y
  `criollo` (`crops.variety`) y para `dht22` y `dht11`.
- **Rangos.** `telemetry.v2` limita la humedad a 0-100 %. El generador recorta a ese rango
  lo que mide el nodo.

## 4. Dataset sintético

No hay lecturas reales de un cultivo. Mientras tanto, el modelo se entrena con un dataset
sintético que cubre las seis reglas.

**Cómo se genera.** Cada fila es un instante independiente de una de las tres variedades, en
partes iguales, con el clima de su zona (`variety_weights` y `climate` en `irrigation.yaml`):

1. Se sortea el **estado real**:
   - una temporada seca o de lluvia, con la mitad de las filas en cada una (régimen bimodal);
   - la lluvia de las últimas 24 h y la probabilidad de lluvia de esa temporada;
   - la humedad del suelo, que sube con la lluvia caída;
   - la temperatura con su curva diaria y la media de la zona de la variedad (Hass, tierra
     fría; Lorena y Criollo, tierra caliente);
   - la humedad del aire, que baja con el calor y sube con la probabilidad de lluvia;
   - la luz según la hora.
2. Se etiqueta ese estado con R1-R6 y la guarda de frío de entrenamiento.
3. Se suma el **ruido del sensor** a lo que verá el modelo: ±0,5 °C del DHT22, 3 puntos de
   humedad del aire y 2 puntos del YL-100 [PROVISIONAL]. La lluvia viene de Open-Meteo y
   no lleva ruido.

Así, cerca de los umbrales, el modelo ve lecturas imperfectas, como en campo, y no copia la
regla al 100 %.

**Supuestos.** Los parámetros del generador están en `synthetic` de `irrigation.yaml`. Son
supuestos para cubrir la regla, **no climatología medida**. En la temperatura se reserva un
4 % de filas cerca del frío para que el modelo vea la regla R4, aunque en Lorena y Criollo,
en tierra caliente, casi nunca ocurra.

**Resultado** con 100.000 filas, el tamaño que pide la ficha de recolección (de 90.000 a
100.000), y semilla 42 (`random_state`):

| Medida | Valor |
|---|---|
| Filas por variedad (Hass / Lorena / Criollo) | 33.227 / 33.444 / 33.329 |
| Clase 1 (regar) | 41,22 % en total; 40,71 % Hass, 41,39 % Lorena, 41,56 % Criollo |
| Filas por regla R1 / R2 / R3 / R4 / R5 / R6 | 5.491 / 4.875 / 10.316 / 2.063 / 36.036 / 41.219 |
| La regla sobre las lecturas con ruido coincide con la etiqueta | 97,90 % |

- **Balance.** La clase 1 queda en 41 %, dentro del rango aceptado de 35 a 65 % [PROPUESTO].
  No hace falta remuestrear. Para que la métrica no se infle, conviene separar
  entrenamiento y prueba de forma estratificada.
- **Techo del modelo.** El 97,9 % es el techo aproximado: las filas que cambian están en el
  borde de R5/R6 y de R4. Un modelo que pase de ahí está aprendiendo el ruido.
- **Metas.** El FDC, la ficha y RNF-01/02 piden exactitud ≥ 80 % y F1 ≥ 0,80 en la clase
  «riego recomendado». Con datos sintéticos se cumplen con holgura. Por eso la evidencia
  fuerte llega con los datos reales (sección 5).

**Armarlo:**

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.dataset
# → ml/data/processed/irrigation/synthetic-v1.csv y su resumen .json (no se suben a git)
```

**Para el entrenamiento.**
- Columnas: las seis de `features` y `irrigation_recommended`.
- `label_rule` y `variety` sirven para revisar el dataset y **no se usan como features**:
  `label_rule` contiene la respuesta, y la variedad no está entre las seis entradas del FDC.

## 5. Cómo se reemplaza con datos reales

1. **Juntar datos.** Lecturas de `telemetry_readings` del entorno controlado y del piloto,
   unidas por finca y hora con `weather_records`:
   - lluvia de las 24 h anteriores;
   - probabilidad del pronóstico vigente en ese momento.
2. **Limpiar.** Se descartan las lecturas inválidas o incompletas, igual que hace el sistema.
3. **Etiquetar.** Se aplica la misma regla, con `label_irrigation` sobre las lecturas reales.
   - El agrónomo o el productor revisa una muestra.
   - Si no está de acuerdo con la regla, se corrige la regla, no la fila.
4. **Mezclar.** Al principio se entrena con datos sintéticos más los reales. La parte
   sintética se reduce a medida que crecen los reales, y se mide siempre sobre datos reales
   que no se usaron en el entrenamiento.
5. **Calibrar.** Cuando haya calibración del YL-100 contra gravimetría (umbrales.md 6.1),
   se actualizan los umbrales en `irrigation.yaml` **y** en el firmware a la vez. Después
   se sube la versión del dataset y se reentrena.

Cada dataset nuevo cambia `DATASET_VERSION` en `dataset.py` y se registra en
`ml/data/README.md`.

## 6. Decisiones

**Tomadas el 2026-11-18** [HECHO]:

| Punto | Decisión | Por qué |
|---|---|---|
| Humedad del suelo para etiquetar | **45 % para regar y 90 % de saturación**, los de `umbrales.md` | `requisitos.md` §4 dice que `umbrales.md` es la única fuente de umbrales. El 35/85 del informe y el 30/85 del firmware tampoco tienen fuente. Se unifican con el firmware cuando se calibre el YL-100 en campo (`umbrales.md` §6.2) |
| Variedades | **Un solo modelo para Hass, Lorena y Criollo**, con la guarda de frío más alta (4,5 °C con DHT22) | La ficha confirma las tres variedades y el FDC fija seis entradas, sin la variedad. Solo R4 cambia entre ellas |
| Tamaño del dataset sintético | **100.000 filas** | Lo pide la ficha de recolección: de 90.000 a 100.000 registros |

**Siguen abiertas:**

| Punto | Por qué importa | Propuesta |
|---|---|---|
| Disparo por nodo (RF-20) | El administrador puede cambiar la humedad de disparo por nodo, pero el modelo aprendió 45 % | El modelo recomienda; la regla del riego automático en el core decide con el ajuste del nodo y las salvaguardas. Se define en la tarjeta de inferencia |
| Significado de la lluvia (`modelo-datos.md` §12) | El entrenamiento y la inferencia deben usar la misma definición | `precipitation_mm` = lluvia de las 24 h anteriores. La tarjeta de clima fijó `precipitation_probability_pct` como la mayor probabilidad de las próximas 12 h [PROVISIONAL]. El dataset sintético no supone un horizonte: sortea la probabilidad de una beta por temporada (`forecast_prob_beta`), así que no hay que regenerarlo. Con datos del piloto se revisa si esa beta se parece a la de 12 h |
| Sensor de temperatura | La guarda de frío cambia 1,5 °C entre DHT22 y DHT11 (`hardware/materiales.md` aún dice [POR CONFIRMAR]) | DHT22 por defecto; `--sensor dht11` si el nodo lleva el DHT11 |
| Luz digital o analógica | La ficha describe la LDR analógica de 0 a 4095; `telemetry.v2` y el modelo la usan digital (`light_detected`) | Mantener la digital del contrato y confirmarlo con la tarjeta de sensores. No cambia la etiqueta, pero sí una de las seis entradas |

## 7. Documentos revisados

El 2026-11-18 se compararon con esta regla el informe de requerimientos (versiones del
10-28 y del 11-05, que `requisitos.md` reemplaza) y la ficha de recolección de información.
Lo que no se adoptó, y por qué:

- **Humedad: alerta de sequía con < 35 % y de saturación con > 85 %** (matriz del informe).
  Son umbrales de alerta (RF-12), sin fuente. La regla usa los de `umbrales.md`.
- **Inhibir el riego automático con probabilidad ≥ 70 % o ≥ 5 mm** (informe). DEC-004 dejó
  solo la probabilidad.
- **Frío con < 10 °C (Hass) y < 15 °C (Lorena)** (informe). Son alertas y no tienen fuente
  (`umbrales.md` §7).
- **De la ficha:** temperaturas y humedad relativa óptimas por variedad, lluvia anual y
  litros por árbol por etapa. No tienen fuente ni deciden el riego en la regla. Los litros
  por etapa pueden servir para la duración del riego (RF-15).
- **«Falta de agua» como motivo para no regar** (ficha). El nodo no lo mide; queda fuera de
  la regla.
