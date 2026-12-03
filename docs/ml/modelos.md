# Modelos de riego: comparación, resultados y puesta en producción

Cómo se entrenan y comparan los modelos de riego con el dataset v2
([`simulacion.md`](simulacion.md)), qué resultados dan, qué dicen los experimentos y qué le falta
al aplicativo para usarlos en una finca real. La decisión está en el
[ADR 0010](../arquitectura/decisiones/0010-modelo-riego-balance-hidrico.md) [PROPUESTO].

- **Código:** `ml/src/avonitor_ml/tasks/irrigation/` (`models.py`, `train.py`, `evaluate.py`,
  `report.py`, `experiments.py`).
- **Configuración:** sección `training` de `ml/configs/irrigation.yaml`.
- **Cifras:** `ml/reports/irrigation/irrigation-0.2.0/` (`report.md`, `metrics.json`,
  `experiments.md`). Todas son de datos **simulados** [MEDIDO en simulación].

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.train        # ~4 min
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.experiments  # ~1 min
```

## 1. Qué se compara

| Candidato | Por qué está |
|---|---|
| Árbol de Decisión | Lo pide el FDC. Se puede leer y explicar |
| Random Forest | Lo pide el FDC. Muchos árboles sobre muestras distintas, más estable que uno solo |
| Gradient Boosting (`HistGradientBoostingClassifier`) | Cada árbol corrige los errores de los anteriores. Es el algoritmo de LightGBM, ya incluido en scikit-learn (sin dependencias nuevas), y maneja los datos faltantes sin imputar |
| Regresión logística | Referencia lineal: si un árbol no le gana, el problema era lineal |
| Líneas base | `rule_v1`: la regla R1-R6 de umbrales.md. `firmware_v15`: la histéresis 30/85 enclavada del prototipo. Es lo que el modelo tiene que superar |

Cada candidato se entrena con tres conjuntos de features:

- `base`: las seis del FDC.
- `temporal`: las seis más las de ventana, 38 en total. Es el conjunto desplegable.
- `context`: además, la textura del suelo. Hoy no se guarda; es un experimento.

## 2. Cómo se evalúa sin engañarse

- **Se separan fincas completas, no filas.** Un 20 % de las fincas (12) queda para la prueba
  final; el modelo nunca las ve, como pasará con una finca nueva. Separar filas al azar inflaría
  las métricas, porque las horas seguidas de una finca se parecen mucho.
- **Validación cruzada agrupada por finca** (5 pliegues) para elegir hiperparámetros, con AUC-ROC
  como criterio, que no depende del umbral.
- **El umbral** se ajusta para maximizar F1 con las predicciones fuera de pliegue. Viaja en
  `metadata.json`; no es 0,5.
- **El modelo final se elige por validación cruzada, no por la prueba.** Con 12 fincas la prueba
  tiene mucha varianza: según qué fincas caigan en ella, cambia el orden entre candidatos
  parecidos. La cifra estable es la de validación cruzada (48 fincas).
- **Una variedad nunca vista:** las fincas Booth 8 se sacan del entrenamiento y solo aparecen en
  la prueba.
- **Clases desbalanceadas:** en Santander llueve mucho y solo el 10,7 % de las decisiones pide
  riego. Por eso se reportan F1, sensibilidad y AUC-PR, no solo exactitud. Un modelo que nunca
  riega tendría 89 % de exactitud.

## 3. Resultados

Validación cruzada sobre 48 fincas (VC) y prueba sobre 12 fincas nuevas:

| Predictor | Features | F1 (VC) | Exactitud (VC) | AUC-ROC (VC) | F1 (prueba) | Exactitud (prueba) | AUC-ROC (prueba) |
|---|---|---|---|---|---|---|---|
| Regla R1-R6 (`rule_v1`) | 6 | — | — | — | 0,27 | 0,60 | — |
| Firmware v1.5 (`firmware_v15`) | 1 | — | — | — | 0,15 | 0,21 | — |
| Árbol de Decisión | 6 | 0,41 | 0,86 | 0,75 | 0,38 | 0,85 | 0,78 |
| Random Forest | 6 | 0,42 | 0,84 | 0,78 | 0,41 | 0,84 | 0,80 |
| Árbol de Decisión | 38 | 0,50 | 0,89 | 0,85 | 0,52 | 0,88 | 0,84 |
| Random Forest | 38 | 0,54 | 0,88 | 0,87 | 0,53 | 0,88 | 0,91 |
| Regresión logística | 38 | 0,57 | 0,89 | 0,90 | 0,50 | 0,88 | 0,91 |
| **Gradient Boosting (elegido)** | 38 | **0,59** | **0,90** | **0,90** | **0,54** | **0,88** | **0,93** |
| Gradient Boosting + textura del suelo | 43 | 0,61 | 0,91 | 0,91 | 0,52 | 0,86 | 0,92 |

**Lo que dicen las cifras:**

1. **Cualquier modelo con features de ventana duplica el F1 de la regla R1-R6** (0,27 → 0,54) y
   supera de lejos a la histéresis del firmware v1.5. Esta última, enclavada hasta 85 %, quiere
   regar casi todo el tiempo con una sonda que no llega a ese valor.
2. **Árbol de Decisión frente a Random Forest (FDC):** con las seis features casi empatan (F1 0,41 y
   0,42);
   con las de ventana, el Random Forest gana (0,54 frente a 0,50). Gradient Boosting supera a
   ambos.
3. **Las features de ventana valen más que el algoritmo.** Pasar de 6 a 38 features sube el F1 de
   0,42 a 0,59. Cambiar de algoritmo con las mismas features, de 0,50 a 0,59.
4. **La textura del suelo aporta poco** (+0,02 en validación cruzada). La autocalibración de 30
   días ya captura buena parte de ella.

**Objetivo del FDC (exactitud y F1 ≥ 0,80):** la exactitud cumple (0,90). El F1 no, con el YL-100
sin calibrar en campo (0,59). La sección 5 muestra qué lo acerca.

## 4. Por escenario

En `report.md`, sección «Por escenario», está el F1 del modelo elegido y de las líneas base para
cada escenario de las fincas de prueba. Lo principal:

- **Variedades.** Booth 8, que el modelo **nunca vio**, queda con F1 0,57, igual que las
  conocidas (0,51-0,57). Los rasgos por raza generalizan.
- **Escenarios difíciles.** En sequía (F1 0,68 frente a 0,51 de la regla), en fincas junto al agua
  (0,68 frente a 0,09) y con la sonda suelta o congelada (0,70-0,75), el modelo le gana a la regla
  con más margen que en promedio.
- **Donde cuesta más:**
  - **Años de La Niña** (0,41): llueve tanto que casi nunca hace falta regar y hay pocos
    positivos.
  - **Nodos con DHT11** (0,40): su resolución de 1 °C y su rango de humedad empobrecen el VPD.
  - **Días con la bomba dañada** (0,09): son pocas filas y la historia de riego engaña.

## 5. Experimentos (`experiments.md`)

**¿Qué limita más, el modelo o el sensor?** Es el mismo Gradient Boosting, con validación
cruzada por finca, cambiando solo el sensor de suelo simulado:

| Sensor | F1 | Exactitud | AUC-ROC | F1 regla R1-R6 |
|---|---|---|---|---|
| YL-100 como está (sin calibrar en campo) | 0,56 | 0,90 | 0,91 | 0,29 |
| YL-100 calibrado en campo y mantenido | 0,71 | 0,94 | 0,97 | 0,40 |
| Sensor capacitivo calibrado | 0,75 | 0,95 | 0,98 | 0,41 |

**Calibrar la sonda en campo vale más que cualquier cambio de algoritmo.** Para calibrar se mide
gravimetría o tensiometría en cada finca (umbrales.md 6.1), y la sonda se mantiene sin corrosión.
Un sensor capacitivo acerca la meta del FDC. Esa es la recomendación de hardware que sale del
modelo.

**Ablación:** cuánto depende el modelo de cada grupo de features.

| Features | F1 | AUC-ROC |
|---|---|---|
| Completo | 0,56 | 0,91 |
| Sin historial de riego | 0,49 | 0,85 |
| Sin estación del año | 0,52 | 0,89 |
| Sin ninguno de los dos | 0,48 | 0,83 |

El historial de riego es información física legítima: el sistema sabe cuándo regó. Pero crea un
riesgo causal (sección 6).

## 6. Enfoque causal

El problema del riego es causal: regar es una **intervención** y lo que importa es su efecto, no
una correlación. Así se tiene en cuenta:

```mermaid
flowchart LR
    C["Clima (ENSO, lluvia, ET0)"] --> W["Agua del suelo"]
    S["Suelo, freático, pendiente"] --> W
    R["Riego: do(riego)"] --> W
    W --> E["Estrés hídrico"]
    W --> Y["Lectura del YL-100"]
    P["Política de riego<br/>(firmware, productor, modelo)"] --> R
    Y --> P
    O["Open-Meteo"] --> P
    C --> O
```

- **La etiqueta es contrafactual.** Responde «¿qué pasaría con do(riego = 0) durante 24 h?», y se
  calcula con el mecanismo físico (FAO-56). Por eso el modelo no aprende a imitar a quien regaba,
  sino la necesidad de agua.
- **El riesgo de confusión.** En datos reales solo se observa lo que pasó con la decisión que se
  tomó, y esa decisión depende de lo que veía quien regaba (`Y → P → R`). Un modelo entrenado sin
  cuidado aprendería la política de riego y no la necesidad. Por eso, con datos reales:
  1. Se registra **quién decidió** cada riego (modelo, regla, productor) y con qué datos
     (`recommendations.inputs`).
  2. La etiqueta real se calcula igual que aquí: con el balance de agua de la finca y la lluvia
     medida, no con «se regó o no».
  3. Para estimar el efecto del riego con datos observacionales se usan métodos causales:
     ponderación por propensión o estimadores doblemente robustos (*doubly robust*).
- **Bucle de retroalimentación.** Cuando el modelo riegue, cambiará la historia de riego que ve
  (sección 5). Hay que vigilar que su desempeño no se degrade y reentrenar con los datos nuevos.
- **Trabajo futuro:** un modelo de *uplift* que estime cuánto reduce el estrés regar ahora frente a
  esperar. Con el simulador se pueden calcular los dos resultados posibles; con datos reales hace
  falta lo del punto anterior.

## 7. Puesta en producción: qué le falta al aplicativo

El core ya guarda fincas, nodos, lecturas y clima (con la ET0 y la lluvia observada), arma la
serie horaria de cada nodo (sección 7.1, `domains/irrigation/inputs.py`), la envía a
`services/inference`, que sirve `irrigation-0.2.0` (sección 7.3), y aplica las reglas duras antes
de guardar la recomendación (`domains/irrigation/recommendation.py`). `avonitor-recommend` corre
cada 30 min ([`infra/README.md`](../../infra/README.md)). **Las features de ventana se calculan en
el servidor, sin cambiar `contracts/`.** El firmware oficial ya publica `telemetry.v2` por Wi-Fi
([`firmware/sensor-node/README.md`](../../firmware/sensor-node/README.md)), pero falta probarlo con
la placa y el broker; mientras tanto las lecturas vienen del simulador o del puente serie con un
ESP32 por USB ([`tools/node-simulator`](../../tools/node-simulator/README.md)).

| Grupo de features | Sale de | Falta |
|---|---|---|
| Seis del FDC | `telemetry_readings` y `weather_records` | — |
| Ventanas del suelo, autocalibración de 30 días, saturación, lecturas faltantes | Serie horaria de `telemetry_readings` | — (el core arma la serie y la inferencia las calcula) |
| Temperatura y VPD de 24 h, horas de luz | `telemetry_readings` | — (copia de la fórmula de `ml/`, vigilada por la prueba de paridad) |
| Lluvia de 24 y 72 h, horas desde la lluvia, ET0, balance climático | Open-Meteo con `past_days` y `et0_fao_evapotranspiration` | — |
| Lluvia y probabilidad pronosticadas a 24 h | Open-Meteo horario hacia adelante | — (agregación de `inputs.py`) |
| Historial de riego | `irrigation_commands` con el ack | Solo ve los riegos que pasan por AvoNitor (7.2) |
| Hora y estación | Reloj, en hora local de Colombia | `farms` no tiene zona horaria: la inferencia usa siempre `America/Bogota` |
| Rasgos de la variedad | `crops.variety` → catálogo `varieties` | — |

**Lo que queda pendiente:**

- Que el firmware oficial publique `telemetry.v2` y ejecute las órdenes (tarjeta «Enviar la
  telemetría y recibir órdenes de riego»).
- Guardar la textura del suelo de la finca (el conjunto `context` la usa; el modelo servido,
  `temporal`, no).
- Que `read_interval_s` llegue al nodo: el core lo guarda en los ajustes del nodo, pero
  `contracts/` no tiene cómo enviarlo.
- Validar el modelo con lecturas reales (sección 8): todas las cifras de este documento son de
  datos simulados.

**Arranque en frío.** Una finca nueva no tiene 30 días de historia, así que la autocalibración
queda vacía. Gradient Boosting está entrenado con esos huecos (las primeras semanas de cada finca
simulada) y decide sin ellos, con menos acierto. La web debería decir que la recomendación mejora
después del primer mes.

**Contradicciones a resolver:**

- RF-11 pide recomendar con cada lectura y `datos-api.md`, cada 30 min (hoy se hace cada 30 min).
- `datos-api.md` usa la versión `irrigation-rf-0.1.0`.

### 7.1 Entrada horaria del servicio de features

`hourly_features.py` es la única definición de las 38 features: con ella se armó el dataset v2 y
con ella las calcula `serving.py` (`latest_features`) desde la serie horaria de **un** nodo. El
core tiene que armar esa serie desde la base con la semántica de esta tabla, que es la que usa
la simulación (detalle en el docstring de `HourlyInputs`), y enviarla a la inferencia (7.3), que
calcula las features con una copia de esta función, exige que sean exactamente
`metadata.features` y decide con `metadata.threshold` (`probabilidad >= umbral`).

**Rejilla de tiempo.** Una fila por hora en punto, **en hora local de Colombia**
(`America/Bogota`, UTC−5, sin horario de verano), sin huecos. La base guarda UTC; `serving.py`
convierte un índice con zona y agrega con `NaN` las horas que no estén. La decisión es la de la
**última fila** (`h`). `hour_*` sale de la hora local y `season_*` del día del año local.

| Entrada | Qué es en la simulación | Cómo lo arma el core |
|---|---|---|
| `soil_moisture_pct` | Lectura del YL-100 del estado del suelo al empezar la hora `h`, antes de la lluvia y el riego de esa hora. Ruido de un promedio de 60 lecturas (`READ_INTERVAL_MS` = 60 s), redondeada a 0,1. 0 % con la sonda suelta, valor repetido con la sonda congelada | Promedio de `telemetry_readings.soil_moisture_pct` con `observed_at` en (h−1 h, h], redondeado a 0,1. `NaN` si no llegó ninguna |
| `air_temperature_c`, `air_humidity_pct` | Valor del DHT en la hora `h`, con su sesgo, ruido y resolución (1 °C y 1 % en el DHT11). `NaN` si el DHT no respondió o el nodo estaba sin conexión | Promedio de las lecturas en (h−1 h, h]; `NaN` si no hay |
| `light_detected` | 0/1: la radiación de la hora superó el umbral del LDR | 1 si al menos la mitad de las lecturas de (h−1 h, h] detectaron luz; `NaN` si no hay |
| `rain_mm` | Lluvia de la **celda** de Open-Meteo (no la de la finca) de la fila con marca `h`: la que cayó en la hora que termina en `h` | `precipitation` de Open-Meteo con `ends_at` = h. Para las horas pasadas, la observación (`past_days`) |
| `et0_mm` | `et0_fao_evapotranspiration` de la celda, con la misma marca | Igual que `rain_mm`. **Hoy el cliente no la pide** |
| `forecast_24h_mm` | Suma de la lluvia pronosticada para las 24 filas con marca `h` … `h + 23` | Suma de `precipitation` del último pronóstico emitido hasta `h`, con `ends_at` en [h, h + 23 h] |
| `precipitation_probability_pct` | Probabilidad de que llueva en esas mismas 24 h (0-100). Open-Meteo no la archiva: se modela desde la cantidad pronosticada | Máximo de `precipitation_probability` horaria de esas 24 filas (equivale a `precipitation_probability_max` del día) |
| `weather_missing` | Caída del servicio de clima (6 al año, de 1 a 12 h): en `h` no hay clima válido | `True` si en `h` no hay un pronóstico vigente (la última consulta exitosa es más vieja que el intervalo de sondeo) |
| `irrigated` | Hubo riego en algún momento de la hora `h` (agua aplicada, `irrigation_mm > 0`) | `True` en cada hora `[h, h + 1 h)` que se cruce con un riego ejecutado (`irrigation_commands` con ack, de `accepted` a `completed`) |
| `variety` | Variedad de la finca | `crops.variety` del cultivo del nodo; se traduce con el catálogo `varieties` de `irrigation.yaml` (una desconocida cuenta como antillana) |

**Qué usa cada feature de la hora `h`.** Las lecturas y sus ventanas incluyen la fila `h`
(«últimas 24 h» = filas h−23 … h). La lluvia, la ET0 y el riego solo usan filas **anteriores** a
`h` («lluvia de 24 h» = filas h−24 … h−1; «horas desde el riego» cuenta desde el último riego
antes de `h`). El pronóstico y la probabilidad son los de la fila `h`.

**Datos faltantes.** Una lectura que no llegó es `NaN` y el modelo decide sin ella. Una
estadística de ventana pide al menos la mitad de las lecturas (12 de 24 h, 84 de 7 días, 360 de
30 días); si no, queda `NaN`. En las sumas de lluvia, ET0 y riego un `NaN` cuenta como 0, así que
una hora pasada sin clima **subestima** la lluvia: el core debe rellenar las horas pasadas con
`past_days` en cuanto vuelva el servicio. `weather_missing` en `h` vuelve `NaN` la lluvia de 24 y
72 h, el pronóstico, la probabilidad, la ET0 de 24 h y el balance de esa hora; no toca la
historia.

**Historia necesaria.** 721 h (30 días y una hora, `MIN_HISTORY_H`) dan las mismas features que
toda la historia. La única que puede mirar más atrás es `soil_saturation_hours`, que cuenta horas
seguidas de saturación sin tope. Con menos historia se calcula igual y las de 30 días quedan
`NaN` hasta reunir 15 días de lecturas (arranque en frío, abajo).

### 7.2 Lo que la simulación supone y el sistema real no puede reproducir igual

- **Riegos que el sistema no ve.** En la simulación `irrigated` incluye todo el riego de la finca:
  calendario, riego manual del productor y la histéresis del firmware. El core solo conoce las
  órdenes de `irrigation_commands`. En una finca que riega por fuera de AvoNitor,
  `irrigation_hours_24h` y `hours_since_irrigation` dirán «no se regó» aunque sí. Hay que dejar
  que el productor registre esos riegos o entrenar con esa historia incompleta.
- **Bomba dañada.** En la simulación una orden sin agua (bomba dañada) no cuenta como riego; en el
  sistema real el ack dice que el relé se activó, no que salió agua.
- **Probabilidad de lluvia inventada.** Open-Meteo no archiva la probabilidad, así que su
  distribución en el dataset v2 es un modelo (`forecast` de `irrigation_simulation.yaml`) y no la
  de Open-Meteo. Hay que comparar la de producción con la del entrenamiento en cuanto haya datos.
- **ET0.** `integrations/weather.py` pide `et0_fao_evapotranspiration` y la guarda en
  `weather_records.et0_mm`; cada refresco trae 3 días atrás y hasta 30 si faltan, y las
  observaciones se conservan (`et0_since_wetting_mm` suma hasta 720 h).
- **Desfase de la lluvia.** En la simulación la lectura de `h` es el suelo al empezar la hora y la
  lluvia con marca `h` cae después; en Open-Meteo esa lluvia ya cayó antes de `h` y un promedio
  de (h−1 h, h] ya la ve en parte. El modelo usa la lluvia de horas anteriores, así que el efecto
  es pequeño, pero existe.
- **Capas.** `services/inference` no puede importar `avonitor_ml` (`AGENTS.md`) ni conocer la base.
  Por eso tiene una copia del cálculo, vigilada por la prueba de paridad (7.3). Mover
  `hourly_features.py` a un paquete compartido evitaría la copia, pero es una frontera nueva
  entre capas (decisión de la coordinación, con ADR).

### 7.3 Cómo se sirve

`services/inference` carga al arrancar el modelo de `IRRIGATION_MODEL_DIR` y expone
`POST /v1/irrigation/predict` ([README](../../services/inference/README.md)): recibe la serie
horaria cruda de un nodo (las columnas de 7.1, con la hora en UTC y la luz como fracción de
lecturas) y devuelve la probabilidad, el umbral, la decisión y las 38 features.

- **Sin `ml/configs`.** El catálogo de variedades y la lista de features salen de
  `feature_config` de `metadata.json`, que `train.export_model` escribe al exportar. A
  `irrigation-0.2.0`, exportado antes, se le agrega con `complete_metadata`
  ([`ml/models/README.md`](../../ml/models/README.md)), sin reentrenar.
- **Copia fiel.** `irrigation_features.py` e `irrigation_series.py` son copia, función por
  función, de `hourly_features.py` (con el VPD, `window_sum` y los rasgos de la variedad) y de la
  parte de `serving.py` que arma la serie: rellenar horas, pasar UTC a `America/Bogota`, `NaN`.
- **Prueba de paridad** (`ml/tests/tasks/irrigation/test_inference_parity.py`; `ml` tiene
  `avonitor-inference` como dependencia de desarrollo para importarla). En una simulación de 4
  fincas y 40 días con semilla fija y 5 horas al azar por finca, compara las features de la
  inferencia con `serving.latest_features` con toda la historia, con 200 h (menos de 721), con
  un 8 % de horas faltantes y sin clima (con una variedad desconocida): igualdad exacta y `NaN`
  en los mismos lugares, directo y pasando por el esquema HTTP. Si alguien cambia una copia sin
  la otra, falla.
- **Misma predicción.** La inferencia predice igual que `serving.predict` (misma fila de
  pandas, `predict_proba` y umbral) y avisa si scikit-learn no es el de `metadata.scikit_learn`.

## 8. Con datos reales

1. **Entorno controlado y piloto.** Guardar todas las lecturas, el clima y las órdenes, y medir
   gravimetría o tensiometría para calibrar la sonda de cada finca. Las lecturas de laboratorio
   ya se pueden juntar con el modo recolección del firmware y `serial_collector`
   ([`firmware/sensor-node/README.md`](../../firmware/sensor-node/README.md)); ningún
   entrenamiento ni evaluación las usa todavía.
2. **Ajustar el simulador.** Mover sus parámetros [PROVISIONAL] (suelo, sonda, ET0, error del
   pronóstico) hasta que reproduzca las lecturas medidas.
3. **Entrenar con mezcla de datos.** Usar datos simulados y reales, y medir **siempre sobre fincas
   reales** que el modelo no vio.
4. **Vigilar en producción.** Registrar cada recomendación con sus entradas, comparar la
   distribución de las features con la del entrenamiento y reentrenar cuando se aparten.
