# Revisión del modelo de riego `irrigation-0.2.0`

Revisión técnica del modelo que recomienda el riego: qué es, qué tan bien funciona, si alguna
alternativa lo mejora, si vale la pena «afinarlo» o reentrenarlo con los datos del piloto y si
escala a muchos nodos. Cada cifra dice cómo se midió y con qué comando se reproduce (sección 8).

- **Fecha:** 2026-11-26. Base: `staging` en `3ca10a5`.
- **Todo lo que mide el modelo es simulación** [MEDIDO en simulación]. No hay ni una etiqueta
  real: en producción hay un nodo (`nodo-esp32-001`) con ~1 día de datos, un riego a mano y
  varias horas con la sonda suelta. Nada de este documento valida el modelo en campo.
- **Máquinas.** Los entrenamientos y la latencia se midieron en `neo` (PC del laboratorio, Intel
  Core i9-14900, 32 hilos). La latencia también se midió en un equipo local de desarrollo (Intel
  Core i7-7700, 8 hilos). Cada cifra de latencia dice dónde se midió.
- **Código nuevo:** `ml/src/avonitor_ml/tasks/irrigation/review_*.py`, con su configuración en
  `ml/configs/irrigation_review.yaml` y sus resultados en `ml/reports/irrigation/revision-modelos/`.
  No cambia `irrigation-0.2.0`, ni `services/`, ni `packages/core`.

## 0. Resumen

| Pregunta | Respuesta corta |
|---|---|
| ¿Qué es el modelo? | Gradient Boosting (`HistGradientBoostingClassifier`) con 38 features, umbral 0,21. Predice «la finca entra en estrés hídrico en 24 h si no se riega» con un balance FAO-56 simulado |
| ¿Funciona? | En simulación ordena bien (AUC 0,93 en 12 fincas nuevas) pero decide con poca precisión: F1 0,54, **100 falsos riegos por cada 1000 decisiones** frente a 25 riegos perdidos |
| ¿Hay fuga de información o un split engañoso? | No se encontró. Separar municipios (AUC 0,902) o años (0,932) da lo mismo que separar fincas (0,905) |
| ¿La etiqueta es razonable? | Sí, físicamente; pero el 90 % de los positivos **ya** está en estrés en la hora de decisión. El modelo es sobre todo un «sensor virtual» del agua del suelo, no un pronóstico. Su techo lo pone la sonda, no el algoritmo |
| ¿Hay un modelo mejor? | No con evidencia. El MLP, el Gradient Boosting balanceado, uno chico, la ventana cruda de 72 h y la regresión logística quedan dentro del intervalo de confianza del actual o por debajo. Los árboles legibles pierden mucho (F1 0,30 con profundidad 4) |
| ¿Red neuronal o XGBoost? | No ahora. El MLP no mejora y la ventana cruda tampoco, así que una red recurrente no tiene de dónde ganar. XGBoost/LightGBM son el mismo algoritmo que ya se usa |
| ¿Y Jev (TypeSafe AI)? | No como reemplazo. Es un modelo genérico en acceso anticipado, alojado en EE. UU., sin ajuste con etiquetas propias documentado. No sabe del suelo ni de RAW, y sin etiquetas reales no habría con qué compararlo. Solo tendría sentido una prueba en sombra, con ADR y política de datos (sección 7) |
| ¿Afinar (*fine-tuning*) con datos del piloto? | Con 7 días de 2 fincas no hay ni un positivo: no hay qué afinar. Con 30-90 días lo único estable es **recalibrar el umbral** (baja los falsos riegos hasta 3 veces). Agregar árboles (*warm start*) o reentrenar con el piloto se sobreajusta a esas fincas |
| ¿Reentrenar ya? | **No.** No hay etiquetas reales y reentrenar con la misma simulación no cambia nada. Primero hace falta medir el agua del suelo en el piloto (sección 5) |
| ¿Escala a muchos nodos? | Sí. La inferencia tarda 14 ms por nodo en `neo` y 36 ms en el equipo local: 200 nodos son 3-7 s de inferencia en la corrida de 30 min. Lo que más pesa son las consultas a la base (no medidas). No hace falta paralelizar todavía |

**Qué hacer:** ahora, dejar el modelo como está, en modo de recomendación, y empezar a juntar las
etiquetas que faltan. Después, recalibrar el umbral por finca y reentrenar con el simulador
ajustado a lo medido. **Qué no hacer:** reentrenar con el día de datos que hay, usar «se regó o
no» como etiqueta, afinar con pocas fincas o agregar XGBoost o PyTorch.

## 1. Cómo se midió

- **Mismo protocolo que `train.py`.** Dataset v2 con clima real (120.000 decisiones, 60 fincas,
  semilla 42), las mismas 12 fincas de prueba, Booth 8 fuera del entrenamiento, validación
  cruzada agrupada por finca (5 pliegues) y el umbral que maximiza F1 fuera de pliegue. El
  modelo de producción (`model.joblib` del 2026-11-19, commit `0efacaa`) da en esas fincas
  AUC 0,9263 y F1 0,5423, **las mismas cifras del informe** (`report.md`): el dataset se
  reprodujo exacto. El Gradient Boosting reentrenado en memoria da AUC 0,926 y F1 0,539: la
  diferencia de F1 sale del redondeo del CSV con que se entrenó el de producción.
- **Lo que se agregó a las métricas de `train.py`:**
  - **ECE** (error de calibración, 10 bins): cuánto se aleja la probabilidad de la frecuencia real.
  - **Falsos riegos y riegos perdidos por cada 1000 decisiones**: el costo de cada error.
  - **Intervalo de confianza del 95 %** remuestreando las 12 fincas de prueba (1000 veces). Las
    horas de una misma finca no son independientes; remuestrear filas daría intervalos falsos.
  - **Latencia** de `predict_proba` con una fila (mediana de 300, con 8 hilos de OpenMP, en
    `neo`) y **tamaño** del `model.joblib`.
- **Pocas fincas.** De las 12 fincas de prueba, 4 nunca necesitan riego (0 % de positivos). El F1
  sale de 8 fincas y su intervalo mide ±0,07. Diferencias menores no se pueden separar del azar.

## 2. Diagnóstico del modelo actual

### 2.1 Qué es

| Parte | Valor | Fuente |
|---|---|---|
| Algoritmo | `HistGradientBoostingClassifier`: 500 árboles de 31 hojas, `learning_rate` 0,05, `min_samples_leaf` 200, `l2_regularization` 1,0 | `metadata.json` |
| Features | 38: las 6 del FDC, ventanas del suelo, autocalibración de 30 días, clima de Open-Meteo, historial de riego, hora, estación y rasgos de la variedad | `irrigation.yaml` |
| Etiqueta | 1 si el agotamiento del suelo pasa RAW (p = 0,5 [PROVISIONAL]) en las próximas 24 h **sin regar**, con la lluvia que de verdad cayó; 0 con helada | `simulation/labels.py` |
| Umbral | 0,21 (máximo F1 fuera de pliegue) | `metadata.json` |
| Positivos | 10,7 % de las decisiones | `simulated-v2.json` |

### 2.2 Métricas en las 12 fincas de prueba

| Métrica | Valor | IC 95 % (fincas) |
|---|---|---|
| AUC-ROC | 0,926 | 0,89-0,97 |
| F1 | 0,539 | 0,47-0,60 |
| Precisión / sensibilidad | 0,42 / 0,75 | — |
| Brier / ECE | 0,072 / 0,068 | — |
| Falsos riegos / riegos perdidos por 1000 decisiones | 100,4 / 24,7 | — |

**Cómo leerlo.** El modelo ordena bien (AUC alto), pero con el umbral de máximo F1 recomienda
regar de más: por cada riego necesario que acierta, sugiere 1,4 innecesarios. La recomendación
corre cada 30 min, así que un 10 % de falsos riegos son unas 4-5 sugerencias innecesarias por
nodo y por día si el riego automático las siguiera. Las reglas duras (lluvia ≥ 70 %, helada)
quitan una parte, no todas. El umbral se eligió para F1, no por el costo de cada error (sección
2.5).

### 2.3 ¿Hay fuga de información o un split engañoso?

| Validación cruzada del modelo actual (sin Booth 8) | Grupos | F1 | AUC-ROC | AUC-PR |
|---|---|---|---|---|
| Por finca (la del proyecto) | 56 | 0,576 | 0,905 | 0,581 |
| Por municipio (fincas vecinas comparten la celda de clima) | 14 | 0,595 | 0,902 | 0,621 |
| Por año calendario (comparten El Niño o La Niña) | 11 | 0,638 | 0,932 | 0,671 |

- **No hay fuga por el clima compartido.** Las 6 localidades de prueba también están en el
  entrenamiento, y cada finca toma una ventana de dos años de 2015-2025. Si eso filtrara
  información, separar municipios o años bajaría la cifra. No baja.
- **Las features solo miran hacia atrás** (`hourly_features.py`: lluvia, ET0 y riego hasta
  `h − 1`), y la prueba de paridad lo vigila. La etiqueta usa el clima de las próximas 24 h: es
  el objetivo, no una fuga.
- **El riesgo real es otro: el historial de riego codifica la política de la finca.** Las fincas
  de secano tienen 43 % de positivos y las de firmware 2,5 %. `irrigation_hours_24h` es la
  segunda feature más usada. Físicamente tiene sentido (si se regó, no hace falta), pero el
  modelo aprendió las políticas **simuladas**. Sin el historial, el AUC baja de 0,91 a 0,85
  (`experiments.md`).

### 2.4 ¿La etiqueta es razonable?

| Medida (fincas de prueba) | Valor |
|---|---|
| Positivos que **ya** están en estrés en la hora de decisión | **90 %** (91,5 % en todo el dataset) |
| Sensibilidad con los que ya están en estrés | 0,77 |
| Sensibilidad con los que entrarán en estrés en las 24 h | 0,56 |
| AUC solo en filas sin estrés actual (lo que de verdad es pronóstico) | 0,877 |
| AUC del agotamiento real del suelo como puntaje (lo que vería un sensor perfecto) | 1,000 |

- **La etiqueta es física y defendible:** RAW es el criterio de FAO-56, se calcula sin regar
  (contrafactual) y no imita a quien regaba.
- **Pero casi nunca es un pronóstico.** Nueve de cada diez «hay que regar» son «el suelo ya
  pasó RAW». El problema real es **estimar el agua del suelo** desde un YL-100 barato y mal
  calibrado. El agotamiento verdadero separa las clases a la perfección (AUC 1,0): todo lo que
  el modelo pierde lo pierde por no ver el suelo.
- **Consecuencia:** el techo lo pone la sonda. Con el YL-100 calibrado en campo el F1 sube de
  0,56 a 0,71, y con un sensor capacitivo a 0,75 (`experiments.md`). Ningún algoritmo de la
  sección 3 se acerca a esa ganancia.
- **El horizonte de 24 h casi no aporta** como está definido: con p = 0,5 [PROVISIONAL] y riego
  por goteo, el suelo rara vez cruza RAW dentro del día. Si la coordinación quiere un pronóstico
  de verdad, la etiqueta debería ser «cruza RAW en 24-72 h y hoy no lo ha cruzado». Es una
  decisión de producto, no un arreglo.

### 2.5 El umbral y el costo de los errores

El mismo modelo con otros umbrales, en las 12 fincas de prueba (`review.md`):

| Umbral | Precisión | Sensibilidad | F1 | Falsos riegos /1000 | Riegos perdidos /1000 |
|---|---|---|---|---|---|
| **0,21 (el de producción)** | 0,421 | 0,748 | 0,539 | 100,4 | 24,7 |
| 0,3 | 0,453 | 0,723 | 0,557 | 85,2 | 27,1 |
| 0,4 | 0,487 | 0,705 | 0,576 | 72,7 | 28,8 |
| 0,5 | 0,517 | 0,682 | 0,589 | 62,2 | 31,0 |
| 0,6 | 0,548 | 0,658 | 0,598 | 53,0 | 33,4 |

- **El umbral pesa más que el algoritmo.** Pasar de 0,21 a 0,5 quita 38 falsos riegos por cada
  1000 decisiones a cambio de 6 riegos perdidos más, y en estas fincas hasta sube el F1. Ningún
  cambio de modelo de la sección 3 mueve tanto los errores.
- **El umbral óptimo cambia de un grupo de fincas a otro**: fuera de pliegue salió 0,21; en las
  fincas de prueba, 0,6 sería mejor. Esta tabla no sirve para elegirlo (sería ajustar con la
  prueba); sí dice que un umbral elegido por F1 en simulación no es confiable en campo.
- **Qué hacer:** que la coordinación fije cuánto cuesta un riego innecesario frente a uno perdido
  (agua, energía, Phytophthora con exceso de agua frente a estrés del árbol) y elegir el umbral
  por ese costo, primero en simulación y luego por finca con datos del piloto (sección 4).

### 2.6 Qué tan transferible es de la simulación al campo

No se puede medir sin datos reales. Lo que sí se sabe:

- **Lo que ayuda.** Las features relativas a la propia sonda (`soil_moisture_relative_30d`, p95
  y p05 de 30 días y caída desde el máximo) le sirven al modelo para otra sonda. Con el
  simulador cambiado (sección 4), el modelo con ellas gana 0,015-0,032 de AUC y 0,03-0,04 de F1
  frente a uno entrenado sin ellas. Booth 8, que el modelo nunca vio, da F1 0,57.
- **La calibración por nodo (ADR 0015) no lo rompe, en simulación.** Con la sonda calibrada sin
  desfase grande, el modelo sin tocar da AUC 0,929 en las 16 fincas del dominio, igual que en sus
  fincas de prueba (0,926). Ojo con un efecto que la simulación no tiene: al cambiar la
  calibración, el core recalcula todo el histórico de golpe, y la autocalibración de 30 días del
  modelo cambia de un análisis al siguiente.
- **Lo que la simulación no reproduce y puede romperlo:**
  - **Riego a mano.** `irrigated` es sí o no por hora. Un riego a mano de 500 ml cuenta igual que
    una hora de goteo (0,4-1,5 mm/h en la simulación), y el historial de riego es la segunda
    feature más usada: el modelo creerá que el suelo recibió agua que no recibió. Conviene
    guardar el volumen y marcar `irrigated` solo desde un mínimo de lámina de agua.
  - **Arranque en frío.** El dataset v2 decide desde el día 7 de cada finca. Con un nodo recién
    instalado, el modelo pierde algo pero no se cae (tabla abajo). El nodo real de hoy está en
    este régimen.
  - **Sonda suelta.** El ADC en 4095 llega como 0 %. La simulación lo tiene (0,5 veces al año,
    de 2 a 48 h), pero varias horas en el primer día de un nodo pesan mucho más en una ventana
    corta: el p05 de 30 días queda en 0 hasta que la ventana se llene. Las reglas duras vetan el
    riego con 0 % en la última hora, pero no limpian la historia.
  - **Probabilidad de lluvia inventada** y suposiciones [PROVISIONAL] de suelo, p y Kc
    (`simulacion.md` §11).

**Arranque en frío** (`review_cold_start.py`; el nodo se instala en una hora al azar de cada
finca de prueba, 100 veces por finca, sin lecturas ni riegos antes; el clima sí está):

| Días desde la instalación | Decisiones | AUC frío / historia completa | F1 frío / completa | Falsos riegos /1000 frío / completa |
|---|---|---|---|---|
| 1 | 1200 | 0,902 / 0,940 | 0,461 / 0,529 | 105,8 / 97,5 |
| 3 | 1200 | 0,895 / 0,937 | 0,481 / 0,519 | 85,8 / 90,8 |
| 7 | 1200 | 0,870 / 0,923 | 0,402 / 0,505 | 90,8 / 90,8 |
| 14 | 1200 | 0,905 / 0,945 | 0,446 / 0,553 | 91,7 / 86,7 |
| 21 | 1200 | 0,910 / 0,925 | 0,470 / 0,493 | 104,2 / 100,0 |
| 31 | 1200 | 0,902 / 0,902 | 0,467 / 0,467 | 110,0 / 110,0 |

Las primeras tres semanas cuestan entre 0,02 y 0,05 de AUC y hasta 0,1 de F1 (el peor punto es
el día 7, cuando las ventanas de 7 días empiezan a llenarse). Cada fila sale de ~100 positivos,
así que ±0,03 es ruido. La web ya debería decir que la recomendación mejora después del primer
mes (`modelos.md` §7).

## 3. Alternativas de modelo

Mismo protocolo y mismas fincas (`review_models.py`). AUC y F1 (VC) son fuera de pliegue en las
fincas de entrenamiento; el resto, en las 12 de prueba. Latencia de `predict_proba` con una
fila en `neo`.

| Candidato | Features | AUC (VC) | F1 (VC) | F1 prueba [IC 95 %] | AUC prueba [IC 95 %] | AUC-PR | ECE | Falsos riegos /1000 | Riegos perdidos /1000 | Latencia (ms) | Tamaño (KB) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Gradient Boosting (actual)** | 38 | **0,902** | 0,592 | 0,539 [0,47-0,60] | 0,926 [0,89-0,97] | **0,658** | 0,068 | 100,4 | 24,7 | 2,6 | 1825 |
| Gradient Boosting balanceado | 38 | 0,904 | 0,596 | 0,526 [0,46-0,59] | 0,925 [0,89-0,97] | 0,652 | 0,092 | 108,7 | 24,0 | 2,5 | 1825 |
| Gradient Boosting chico (100 árboles de 15 hojas) | 38 | 0,902 | 0,588 | 0,525 [0,46-0,59] | 0,910 [0,86-0,96] | 0,605 | 0,062 | 104,8 | 25,7 | 0,8 | 230 |
| Árbol de profundidad 4 (legible) | 38 | 0,819 | 0,520 | 0,303 [0,21-0,38] | 0,791 [0,70-0,89] | 0,337 | 0,107 | 236,5 | 38,0 | 0,3 | 5 |
| Árbol de la búsqueda (profundidad 8) | 38 | 0,847 | 0,503 | 0,523 [0,43-0,57] | 0,842 [0,76-0,92] | 0,420 | 0,089 | 85,2 | 32,9 | 0,3 | 19 |
| Regresión logística | 38 | 0,896 | 0,565 | 0,505 [0,44-0,57] | 0,905 [0,86-0,95] | 0,571 | **0,037** | 97,1 | 32,0 | 0,6 | 5 |
| MLP (64, 32) | 38 | 0,868 | 0,505 | **0,562** [0,49-0,61] | **0,928** [0,90-0,95] | 0,636 | 0,080 | 98,0 | **21,3** | 0,6 | 156 |
| MLP con la ventana cruda de 72 h («secuencial») | 158 | 0,889 | 0,519 | 0,452 [0,38-0,52] | 0,875 [0,83-0,93] | 0,463 | 0,127 | 164,4 | 21,2 | 0,8 | 927 |
| Gradient Boosting + ventana cruda de 72 h | 182 | **0,910** | **0,606** | 0,506 [0,43-0,59] | 0,920 [0,88-0,97] | 0,631 | 0,082 | 120,0 | 24,0 | 3,0 | 2004 |

**Lo que dicen las cifras:**

1. **Ninguna alternativa le gana al actual con evidencia.** El MLP tiene el mejor F1 de prueba
   (0,562), pero su intervalo se cruza con el del actual y en validación cruzada es peor (AUC
   0,868 frente a 0,902, F1 0,505 frente a 0,592). Su umbral óptimo es muy bajo (0,09) y
   cambiaría mucho con otros datos. Con 12 fincas de prueba, eso es ruido.
2. **La ventana cruda no agrega información.** Darle al MLP 72 h de lecturas, lluvia, ET0 y riego
   en lugar de las features de ventana empeora todo (AUC 0,875). Dársela al Gradient Boosting
   además de las 38 sube la VC un poco (0,910) y baja la prueba (0,920). Las features hechas a
   mano ya capturan la secuencia. **Un modelo recurrente o convolucional (PyTorch) no tiene de
   dónde ganar** con estas entradas, y además exigiría una dependencia pesada en la inferencia.
3. **Un árbol legible cuesta demasiado.** Con profundidad 4 el F1 cae a 0,30 y los falsos riegos
   se duplican. Su primer corte es `soil_moisture_max_24h_pct ≤ 19,9`: confirma que lo que
   decide es el suelo (`review.md` trae el árbol entero). Sirve para **explicar** el modelo en
   el documento de grado, no para decidir.
4. **El modelo chico casi no pierde.** Es 8 veces más chico (230 KB) y 3 veces más rápido, con
   la misma VC (0,902) y 0,016 menos de AUC en prueba. Hoy la latencia no es un problema
   (sección 6), así que no hay motivo para cambiarlo, pero si el modelo tuviera que ir al ESP32
   o a un equipo pequeño, es la opción.
5. **Balancear las clases no ayuda:** mismo AUC, peor calibración (ECE 0,092). El umbral ya
   corrige el desbalance.
6. **La regresión logística es la mejor calibrada** (ECE 0,037) a cambio de 0,02 de AUC. Si la
   web va a mostrar la probabilidad como un porcentaje, conviene calibrar la del Gradient
   Boosting (isotónica o Platt fuera de pliegue) antes de mostrarla.

### 3.1 Sobre «una red neuronal o un modelo de decisiones como Jev haciéndole *fine-tuning*»

- **«Jev»** es un modelo de decisión de TypeSafe AI, un servicio externo. Se evalúa en la
  sección 7.
- **XGBoost o LightGBM** (árboles de decisión potenciados) son el mismo algoritmo que el modelo
  actual: `HistGradientBoostingClassifier` es la versión por histogramas, como LightGBM, ya
  incluida en scikit-learn y con soporte de datos faltantes. Cambiarlo daría, como mucho,
  diferencias del orden del ruido medido aquí (±0,07 de F1) y una dependencia nueva. **No se
  recomienda agregarlos.** Tendrían sentido solo si hiciera falta algo que scikit-learn no tiene
  (por ejemplo, entrenar en GPU con millones de filas), y hoy no es el caso.
- **Una red neuronal** (el MLP de la tabla) no mejora con 38 features tabulares, como suele pasar
  con datos tabulares chicos. Con la ventana cruda empeora.
- **«Fine-tuning»** aquí puede significar tres cosas, de menos a más datos:
  1. **Recalibrar** el umbral o la probabilidad con datos de una finca (Platt o isotónica).
  2. **Afinar** el modelo preentrenado en simulación con datos del piloto: agregarle árboles
     (`warm_start` del Gradient Boosting) o seguir entrenando la red (`partial_fit`).
  3. **Reentrenar** con simulación y datos reales mezclados, con más peso a los reales.

  La sección 4 mide las tres. Ninguna tiene sentido sin etiquetas reales, y hoy no hay ninguna.

## 4. ¿Sirve afinar con pocos datos del piloto?

No hay etiquetas reales, así que el piloto es un **banco de pruebas simulado**
(`review_adaptation.py`): 16 fincas nuevas (semilla 2026) con supuestos distintos a los del
entrenamiento. Dos fincas tienen los primeros 7, 30 o 90 días etiquetados. Se mide en las mismas
fincas desde el día siguiente y en las otras 14. Tres dominios:

- `calibration`: solo la sonda calibrada por nodo (lo que trae el ADR 0015).
- `moderate`: además p = 0,4 y la mitad de las fincas con riego a mano.
- `strong`: una sonda que lee más seco y con más curva que cualquiera de la simulación, p = 0,35 y
  el 70 % con riego a mano.

Resumen de las fincas **nuevas** del piloto (AUC / F1 / falsos riegos por 1000); el detalle,
con las mismas fincas, está en `adaptation.md`:

| Dominio | Días etiquetados (filas / positivos) | Sin ajuste | Umbral | Platt | Agregar 50 árboles | Solo piloto | Simulación + piloto ×20 |
|---|---|---|---|---|---|---|---|
| `calibration` | 7 (199 / 0) | 0,916 / 0,565 / 41 | — | — | — | — | — |
| `calibration` | 30 (860 / 67) | 0,916 / 0,565 / 41 | 0,916 / 0,539 / 18 | 0,916 / 0,537 / 17 | 0,879 / 0,398 / 14 | 0,650 / 0,146 / 67 | 0,915 / 0,477 / 8 |
| `calibration` | 90 (2518 / 894) | 0,916 / 0,565 / 41 | 0,916 / 0,563 / 46 | 0,916 / 0,562 / 48 | 0,862 / 0,320 / 42 | 0,627 / 0,202 / 124 | 0,913 / 0,545 / 23 |
| `moderate` | 30 (860 / 179) | 0,905 / 0,628 / 31 | 0,905 / 0,603 / 21 | 0,905 / 0,624 / 29 | 0,871 / 0,566 / 56 | 0,728 / 0,450 / 176 | 0,902 / 0,632 / 84 |
| `moderate` | 90 (2518 / 1145) | 0,905 / 0,628 / 31 | 0,905 / 0,619 / 27 | 0,905 / 0,619 / 27 | 0,880 / 0,532 / 40 | 0,724 / 0,475 / 134 | 0,903 / 0,597 / 22 |
| `strong` | 30 (860 / 236) | 0,829 / 0,582 / 120 | 0,829 / 0,566 / 73 | 0,829 / 0,572 / 81 | 0,830 / 0,506 / 35 | 0,729 / 0,273 / 40 | 0,822 / 0,554 / 219 |
| `strong` | 90 (2518 / 1313) | 0,829 / 0,582 / 120 | 0,829 / 0,516 / 44 | 0,829 / 0,535 / 50 | 0,743 / 0,489 / 123 | 0,696 / 0,400 / 159 | 0,814 / 0,555 / 105 |

Techo de referencia: un Gradient Boosting entrenado **solo** con las 16 fincas de cada dominio
(validación cruzada por finca) da AUC 0,813, 0,792 y 0,735. Es **peor** que el modelo de
simulación sin tocar (0,916, 0,905 y 0,829).

**Conclusiones:**

1. **Una semana no alcanza para nada.** En los 7 primeros días de las dos fincas no hubo ni un
   positivo en ningún dominio. En temporada de lluvias de Santander puede pasar un mes sin que
   haga falta regar. Afinar exige que el piloto cubra una temporada seca.
2. **Recalibrar el umbral es lo único que funciona con pocos datos.** No cambia el orden (AUC),
   y en el dominio `strong` baja los falsos riegos de 120 a 44-73 por 1000 en las fincas nuevas
   (de 203 a 70-126 en las del piloto). A veces cuesta algo de F1. Platt da lo mismo.
3. **Afinar el modelo con dos fincas se sobreajusta.** Agregar árboles mejora a veces las fincas
   del piloto, pero empeora las nuevas (AUC de 0,916 a 0,862 en `calibration` con 90 días).
   Entrenar solo con el piloto es lo peor en todos los casos. Mezclar simulación y piloto no es
   estable: unas veces reduce los falsos riegos y otras los duplica.
4. **La variedad de fincas vale más que el parecido del dominio.** 47 fincas simuladas con
   supuestos «equivocados» generalizan mejor que 13 fincas del dominio correcto. Un modelo solo
   con datos reales necesitará muchas fincas, no muchos días de pocas fincas.

**Límite de este experimento:** el piloto sale del mismo simulador, con otros parámetros. Si el
campo se aparta de la simulación de una forma que el simulador no tiene (por ejemplo, el riego a
mano de la sección 2.6), estas cifras no lo dicen.

## 5. ¿Reentrenar ya? Plan para el piloto

**No vale la pena reentrenar ahora.**

- No hay ni una etiqueta real. La etiqueta del modelo es «el suelo pasó RAW», y eso solo se sabe
  midiendo el agua del suelo. Ni la lectura del YL-100, ni «se regó o no», ni la respuesta del
  productor a «¿Fue correcta?» la reemplazan: las tres dependen de la sonda o de la política de
  riego (`modelos.md` §6).
- Reentrenar con la misma simulación da el mismo modelo. La calibración por nodo (ADR 0015) no
  lo pide: en simulación el modelo actual la tolera (sección 2.6).
- Un día de un nodo, con horas de sonda suelta, no le enseña nada a un modelo de 38 features.

**Qué recolectar en el piloto** (de lo más barato a lo más caro):

| Qué | Para qué | Cuánto |
|---|---|---|
| Todas las lecturas con `soil_adc_raw`, el clima y cada recomendación con sus entradas (ya se guarda) | Comparar la distribución de las 38 features con la del entrenamiento | Desde ya |
| Cada riego, con **volumen o duración** (válvula y a mano) | Historial de riego fiel; hoy un riego a mano de 500 ml cuenta como una hora de goteo | Cada riego |
| **Humedad gravimétrica o tensiómetro** junto a cada sonda (`umbrales.md` §6.1) | Es la etiqueta: agua del suelo real frente a RAW, y la curva de la sonda | 2-3 veces por semana por nodo, más en una sequía |
| Textura del suelo y profundidad de raíces de cada finca | Calcular TAW y RAW reales; el conjunto `context` | Una vez por finca |
| Días con riego a propósito y días sin regar (con permiso del productor) | Ver la respuesta del suelo al riego: la parte causal | Unos días por finca |

**Cuánto tiempo.** La sección 4 dice que con 30 días hay positivos solo si el período es seco.
Para un reentrenamiento útil: **al menos 5 nodos en 2-3 fincas, 90 días que incluyan una
temporada seca** (el régimen es bimodal, con lluvias en marzo-mayo y septiembre-noviembre según `umbrales.md` §1; quedan diciembre-febrero y junio-agosto) y unas 30 mediciones de suelo
por nodo. Con eso se puede medir el modelo en fincas reales; para afinarlo hace falta más.

**Plan:**

1. **Ahora (2 semanas).** El modelo sigue como está, recomendando y sin regar solo
   (ADR 0013). Guardar el volumen de cada riego a mano. Hacer un reporte de deriva: la
   distribución de las features del nodo real frente a la del dataset v2.
2. **Piloto (3 meses).** Recolectar la tabla de arriba. Cada mes, medir el modelo contra las
   mediciones de suelo y **recalibrar el umbral por finca** (sección 4) si los falsos riegos
   pasan lo que la coordinación tolere.
3. **Simulador v3.** Ajustar los parámetros [PROVISIONAL] (curva de la sonda, p, infiltración)
   hasta que la simulación reproduzca lo medido, regenerar el dataset y reentrenar con el mismo
   protocolo. Ese es el reentrenamiento que vale la pena.
4. **Mezcla real + simulación.** Solo con ≥ 5 fincas etiquetadas, evaluando siempre con fincas
   reales que el modelo no vio.

**Qué no hacer:** usar «se regó o no» como etiqueta (aprendería al productor, no al suelo);
afinar con una o dos fincas; reentrenar sin una evaluación en fincas reales; cambiar el umbral
en caliente sin registrar la versión.

## 6. Muchos nodos a la vez

### 6.1 Cuánto tarda la inferencia

Medido con `review_latency.py`: una serie simulada de 721 h (244 KB de JSON para la
recomendación, 24 KB para la calidad), 200 llamadas seguidas contra `uvicorn` con un worker,
como el `Dockerfile`, con el `model.joblib` de producción. Detalle en `latency.json`.

| Máquina | `/v1/irrigation/predict` p50 / p95 | `/v1/reading-quality/check` p50 / p95 |
|---|---|---|
| `neo` (i9-14900) | 12,4 / 16,5 ms | 1,8 / 2,0 ms |
| `neo` con `OMP_NUM_THREADS=1` | 9,4 / 9,9 ms | 1,7 / 1,8 ms |
| Equipo local (i7-7700) | 30,5 / 34,7 ms | 5,0 / 6,4 ms |

En el proceso (mediana de 200, en `neo`), una predicción se reparte así: validar el JSON 1,1 ms,
armar la serie 1,8 ms, calcular las 38 features 3,1 ms y `predict_proba` 3,4 ms (2,0 ms con un
hilo). `predict_proba` con **200 filas a la vez** tarda 3,4-3,6 ms, casi lo mismo que con una.

### 6.2 Cuánto tarda la corrida de 30 min

La corrida es en serie: por cada nodo, ajusta la calibración, arma la serie desde la base, llama
a las dos inferencias, guarda la recomendación y decide el riego automático. La inferencia está
medida; las consultas a la base **no** (no se tocó la base de producción). Para estimarlas se
supone 0,3 s por nodo (base en la misma red) o 1 s por nodo (base remota, ~10 consultas con
~100 ms de ida y vuelta). Son supuestos, no mediciones.

| Nodos | Inferencia en `neo` | Inferencia en el equipo local | Total con 0,3 s de base por nodo | Total con 1 s de base por nodo |
|---|---|---|---|---|
| 10 | 0,14 s | 0,36 s | ~3,5 s | ~10 s |
| 50 | 0,7 s | 1,8 s | ~17 s | ~52 s |
| 200 | 2,8 s | 7,1 s | ~67 s | ~3,5 min |

Hay margen de sobra: con 1 s por nodo, la corrida llena los 30 min recién hacia 1.800 nodos. La
inferencia es una fracción menor del total.

### 6.3 Estado compartido y supuestos de un solo nodo

- **La inferencia no tiene estado.** Carga un modelo al arrancar y cada petición trae toda la
  serie del nodo. No hay caché ni nada por nodo o por finca. Dos copias de la API no se pisan:
  `scheduled_run_done` evita repetir la corrida.
- **Supuestos que sí son globales:**
  - Un solo modelo y **un solo umbral (0,21) para todas las fincas y variedades.** La sección 4
    muestra que el umbral por finca es lo primero que conviene ajustar.
  - La hora local es siempre `America/Bogota` (`farms` no tiene zona horaria). Sirve en
    Colombia.
  - El clima es por finca: dos nodos de la misma finca ven el mismo. Está bien mientras la finca
    sea una celda de Open-Meteo.
  - La calibración, la serie y el riego (con el riego a mano) son por nodo.
- **¿Generaliza entre fincas?** En simulación, sí, con variación. Separar municipios da lo
  mismo que separar fincas (sección 2.3). En las 8 fincas de prueba con positivos, el AUC va de
  0,865 a 0,992 y el F1 de 0,25 a 0,74 (`review.md`, «Por finca»). Las features relativas
  ayudan (sección 2.6).

### 6.4 ¿Hace falta paralelizar, hacer lotes o caché?

**No todavía.** Si algún día hace falta (cientos de nodos con base remota, o recomendar con cada
lectura como pide RF-11):

1. **Primero la base**: traer la serie de varios nodos en una consulta, o correr la corrida con
   varios procesos. Ahí está casi todo el tiempo.
2. **Reutilizar el cliente HTTP.** `integrations/inference.py` crea un `httpx.Client` por
   llamada (dos conexiones nuevas por nodo). Pasar uno compartido es un cambio chico.
3. **Cuidado al llamar a la inferencia en paralelo.** Con un worker, 2 a 8 clientes a la vez
   **bajan** el rendimiento de 70 a ~20 peticiones/s en `neo`: los hilos de OpenMP de
   `predict_proba` compiten entre sí y con el GIL. Con `OMP_NUM_THREADS=1` sube a 102/s con un
   cliente y 93/s con dos, y sigue bajando con más. Para paralelizar de verdad: varios workers
   de `uvicorn` (procesos) con `OMP_NUM_THREADS=1`.
4. **Un endpoint por lotes** ahorraría poco: `predict_proba` con 200 filas cuesta lo mismo que con
   una, pero las features (3 ms) y la validación (1 ms) son por nodo. Solo vale si cientos de
   nodos se recomiendan a la vez. Cambiaría el contrato con el core.

## 7. Jev (TypeSafe AI) como alternativa al modelo local

La persona preguntó por **Jev**, un modelo de decisión de TypeSafe AI. Aquí solo hay lectura de
fuentes públicas: no se creó ninguna cuenta, no se envió ningún dato y no se instaló nada. Todo se
consultó el 2026-11-26 y es lo que **dice el proveedor**: no hay evaluaciones independientes.

### 7.1 Qué es, según las fuentes

| Dato | Lo que se encontró | Fuente |
|---|---|---|
| Qué hace | «System One model»: no genera texto; responde preguntas tipadas sobre un *state* con un valor tipado. Tipos: `choice` (elección, con probabilidades y confianza), `score` (puntaje en una rúbrica, con probabilidades y confianza), `noul` (si un enunciado es cierto, de 0 a 1) y `box` (ubicar algo en una imagen) | [docs.typesafe.ai](https://docs.typesafe.ai/introduction) (oficial) |
| Entrada | `state` es «texto, JSON o imágenes». Las preguntas se escriben en lenguaje natural (`instructions`, `criteria`). Contexto de 32.000 tokens | [Quick Start](https://docs.typesafe.ai/introduction/quickstart.md) (oficial); [Vercel AI Gateway](https://vercel.com/ai-gateway/models/typesafe-ai/jev.md) |
| API | `POST https://api.typesafe.ai/v1/systemone`, con token *Bearer* de la consola. También se ofrece por AI/ML API y Vercel AI Gateway | Quick Start (oficial); [AI/ML API](https://docs.aimlapi.com/api-references/decision-models/typesafe/jev) |
| Fecha y estado | Anuncio del 15-09-2026, «available today in early access». AI/ML API lo marca como experimental y no listo para producción | [blog oficial](https://typesafe.ai/blog/introducing-system-one-models-and-jev); AI/ML API |
| Latencia | «70ms-500ms» de punta a punta | blog oficial |
| Precio | US$42 por mil millones de tokens de entrada (= US$0,042 por millón); la salida no se cobra. AI/ML API muestra en otra página US$0,0578 por millón. La propia página pregunta si el precio es temporal o subsidiado y no responde | [typesafe.ai](https://typesafe.ai); AI/ML API |
| Ajuste con datos propios (*fine-tuning*, ejemplos, etiquetas) | **No está documentado.** Un listado de terceros dice «Fine-Tuning: Not available». Pesos cerrados, sin alojamiento propio | [innFactory](https://innfactory.ai/en/ai-models/typesafe-jev/) (terceros) |
| Datos | «The Services are hosted in the United States». No da un plazo de retención de las entradas («as long as reasonably necessary»). Dice que no entrena con las entradas del cliente. La retención cero sería solo para clientes empresariales (fuentes de terceros) | [política de privacidad](https://typesafe.ai/legal/privacy-policy) (oficial); [Safeguard](https://safeguard.sh/models/typesafe-jev) |

Lo del texto que pegó la persona coincide con las fuentes oficiales (fecha, tipos de respuesta,
latencia y precio). La «probabilidad calibrada» es la del proveedor sobre sus propias tareas: no
hay ninguna medición de calibración en un problema como el nuestro.

### 7.2 Cómo se le plantearía el riego

- **La pregunta.** Un `noul` («el suelo de este nodo necesita riego en las próximas 24 h») o un
  `choice` («regar», «esperar»), con el *state* en JSON.
- **Qué se le manda.** La serie cruda de 721 h son 244 KB de JSON: unos 60.000-80.000 tokens (estimado
  con 3-4 caracteres por token), más que los 32.000 de contexto. Habría que mandar **las 38 features** que ya calcula la inferencia
  (o un resumen de 24-72 h), más la variedad, la finca y el clima: unos 1.000-2.000 tokens.
- **Lo que no puede hacer.** Jev no conoce la física del problema: ni la curva del YL-100, ni la
  textura del suelo, ni RAW. Sin ajuste con etiquetas propias, responde con su conocimiento
  general de qué significa «humedad 35 %». La sección 2.4 muestra que la etiqueta depende de
  estimar el agua del suelo desde una sonda mal calibrada, y eso no se infiere sin datos de esa
  sonda.

**Costo y latencia estimados** (2.000 tokens por llamada, US$0,042 por millón, una llamada por
nodo cada 30 min = 48 al día; latencia de 70-500 ms del proveedor, en serie como hoy):

| Nodos | Llamadas al día | Tokens al día | Costo al mes | Tiempo de la corrida (solo Jev) |
|---|---|---|---|---|
| 1 | 48 | 96.000 | ~US$0,12 | 0,07-0,5 s |
| 50 | 2.400 | 4,8 M | ~US$6 | 3,5-25 s |
| 200 | 9.600 | 19,2 M | ~US$24 | 14-100 s |

Con el precio de AI/ML API (US$0,0578) sale un 38 % más. Es barato, pero el modelo local cuesta
cero y tarda 14 ms por nodo en `neo` (sección 6.1).

**Sin internet o con el servicio caído.** La recomendación ya tolera la inferencia caída: guarda
«sin inferencia», no riega y sigue con el siguiente nodo (`recommendation.decide`). Con Jev sería
igual, pero con un punto de falla más fuera del control del proyecto, en una zona rural con
conexión inestable. El modelo local corre en el mismo servidor y no depende de esa conexión.

### 7.3 Qué exige el repositorio

- **Un ADR aprobado por la coordinación.** Es un servicio externo nuevo y una frontera nueva:
  hoy la inferencia es local y no conoce la base (`AGENTS.md`). El cliente iría en
  `packages/core/src/avonitor_core/integrations/` o en `services/inference`, y eso se decide en el
  ADR.
- **Política de datos.** Mandarle lecturas, ubicación o variedad de una finca es transmitir datos a
  un tercero en EE. UU. Hay que actualizar `apps/web/src/features/legal/` (encargado del
  tratamiento y transmisión internacional) y subir `LEGAL_VERSION` (hoy `2026-11-26` en
  `apps/web/src/lib/legal.js`) en el mismo PR.
- **Las salvaguardas del riego no dependen de él.** Igual que hoy con el modelo local, las reglas
  duras (helada, lluvia, datos inválidos) y las del relé siguen en el core y en el firmware.

### 7.4 Cómo sería una prueba (no se hizo)

1. **Primero en simulación, sin datos de fincas.** Mandar las 38 features de las 12 fincas de
   prueba del dataset v2 (datos sintéticos, ninguna persona ni finca real) y medir AUC, F1, ECE y
   falsos riegos con el mismo protocolo de la sección 3. Es la única forma de compararlo con una
   etiqueta conocida. Una muestra de 2.000 decisiones costaría menos de US$0,20. Requiere una
   cuenta y la aprobación de la coordinación.
2. **Solo si en simulación se acerca al modelo local, una prueba en sombra.** Con el ADR y la
   política actualizados, Jev responde en paralelo sin actuar; se guarda su respuesta junto a la
   recomendación local y se compara con las mediciones de suelo del piloto (sección 5) y con las
   respuestas de «¿Acertó este aviso?». Esas respuestas no bastan solas: dependen de lo que vio
   el productor (sección 5).

### 7.5 Recomendación

**No conviene ahora como reemplazo, y es dudoso que aporte como complemento.**

- El problema no es de razonamiento general, es de **estimar el agua de un suelo concreto con
  una sonda concreta**. Un modelo genérico sin ajuste con nuestras etiquetas no tiene esa
  información, y sin etiquetas reales no habría cómo saber si acierta.
- Lo que falta (las mediciones de suelo) tampoco lo resuelve Jev: con esas mediciones, el modelo
  local se recalibra y se reentrena (secciones 4 y 5) sin servicio externo, sin costo y sin
  mandar datos de las fincas a un tercero.
- Está en acceso anticipado, no documenta ajuste con datos propios ni plazos de retención, y su
  precio puede ser promocional.
- **Cuándo tendría sentido:** si la coordinación quiere evaluarlo, con el paso 1 de 7.4 en
  simulación. Si allí no iguala el AUC del modelo local (0,926), se descarta sin tocar datos
  reales. Otro uso posible, más natural para un modelo de texto: clasificar notas del productor
  o de los riegos a mano («regué con balde», «se cayó la sonda»), pero eso es otro problema y
  necesita su propio ADR.

## 8. Lo que quedó dudoso

- **Todo es simulación.** Ninguna cifra dice cómo le irá al modelo con el nodo real.
- **El piloto de la sección 4 es el mismo simulador** con otros parámetros: mide los métodos de
  ajuste, no el campo.
- **12 fincas de prueba, 4 sin positivos.** Diferencias de F1 menores a ~0,07 son ruido.
- **La base no se midió.** Los totales de la sección 6.2 dependen de un supuesto.
- **La tabla de umbrales (2.5) usa las fincas de prueba.** Sirve para ver el costo de cada error,
  no para elegir el umbral: eso se hace fuera de pliegue o con datos del piloto.
- **Jev no se probó.** Todo lo de la sección 7 sale de lo que publica el proveedor; los tokens
  por llamada son una estimación.
- **No se probaron:** Random Forest (ya está en `report.md`), restricciones monótonas en el
  Gradient Boosting (p. ej., más humedad → menos riego) ni calibración isotónica. Las tres son
  baratas y sin dependencias; las restricciones monótonas podrían ayudar a transferir a campo.

## 9. Cómo reproducirlo

Requiere el clima descargado (`climate_sources`, `simulacion.md` §10). En `neo` cada script
tarda: `review_models` ~3,5 min, `review_adaptation` ~1 min y `review_cold_start` ~1 min.

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.simulated_dataset   # dataset v2
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_models       # secciones 2 y 3
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_adaptation   # sección 4
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_cold_start   # arranque en frío
# Sección 6: la inferencia con el modelo y la medición contra ella
IRRIGATION_MODEL_DIR=ml/models/irrigation/irrigation-0.2.0 \
  uv run --package avonitor-inference uvicorn avonitor_inference.main:app --port 8001 &
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.review_latency --url http://127.0.0.1:8001
```

El desglose en el proceso de la sección 6.1 se midió con un script aparte que llama a
`series_from_hours`, `latest_features` y `predict_proba` de `avonitor_inference`. No está en el
repositorio porque `ml/src` no debe importar los servicios.
