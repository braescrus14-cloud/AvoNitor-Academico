# Simulador agrohidrológico del riego (dataset v2)

Este documento explica cómo se arma el dataset v2 del modelo de riego: qué simula, con qué datos
reales y qué fuentes, qué se midió para validarlo y qué no resuelve todavía. Los resultados de
los modelos están en [`modelos.md`](modelos.md) y la decisión, en el
[ADR 0010](../arquitectura/decisiones/0010-modelo-riego-balance-hidrico.md) [PROPUESTO].

- **Código:** `ml/src/avonitor_ml/tasks/irrigation/simulation/` (simulador),
  `climate_sources.py` (descarga del clima real), `simulated_dataset.py` (arma el dataset),
  `varieties.py` (rasgos de cada variedad).
- **Valores:** `ml/configs/irrigation_simulation.yaml`. Cada número dice de dónde sale:
  [FAO-56], [UMBRALES x.y] o [PROVISIONAL].
- **Pruebas:** `ml/tests/tasks/irrigation/simulation/`.

## 1. Por qué hacía falta

En el dataset v1 la etiqueta sale de la regla R1-R6 ([`etiquetado.md`](etiquetado.md)) aplicada a
las mismas lecturas que ve el modelo. El resultado es predecible: un Árbol de Decisión de
profundidad 5 vuelve a encontrar los umbrales de la regla (45,14 % de suelo, 70 % de
probabilidad de lluvia, 4,54 °C y 15 mm). Además el Árbol y el Random Forest empatan (97,84 % y
97,86 %) en el techo que pone el ruido. Así, la comparación que pide el FDC no dice nada, y el
modelo no aporta más que la regla.

El v2 cambia la pregunta. En lugar de «¿qué diría la regla?», pregunta **«¿entrará la finca en
estrés hídrico en las próximas 24 h si no se riega?»**. La respuesta sale de la física del agua
en el suelo, que el modelo no ve, y no de las lecturas.

## 2. Qué simula

```mermaid
flowchart LR
    ENSO["ENSO (ONI)"] --> CLIMA["Clima real de la finca<br/>lluvia, temperatura, HR, sol, viento"]
    MUN["Municipio y altitud"] --> CLIMA
    CLIMA --> ET0["ET0 horaria (FAO-56)"]
    CLIMA --> SUELO
    ET0 --> SUELO["Agua en la zona de raíces<br/>(balance horario)"]
    FINCA["Finca: textura, raíces, pendiente,<br/>camellones, río y freático, Kc"] --> SUELO
    RIEGO["Riego (manejo de la finca)"] --> SUELO
    SUELO --> ESTRES["Estrés hídrico<br/>(etiqueta contrafactual)"]
    SUELO --> SONDA["YL-100: curva, deriva, sal,<br/>congelada, suelta"]
    CLIMA --> DHT["DHT11/DHT22, LDR"]
    CLIMA --> OM["Lo que ve el sistema: Open-Meteo<br/>(con su sesgo y su error de pronóstico)"]
    SONDA --> RIEGO
    SONDA --> FEAT["Features del modelo"]
    DHT --> FEAT
    OM --> FEAT
    RIEGO --> FEAT
```

La simulación avanza hora a hora porque el riego depende de lo que lee el nodo, y lo que lee
depende del agua que dejó el riego anterior. 60 fincas × 2 años se simulan en unos 8 s.

## 3. Clima real de Santander

`python -m avonitor_ml.tasks.irrigation.climate_sources` descarga todo a
`ml/data/external/climate/`, que no se versiona. Junto a los datos guarda un `manifest.json` con
el origen y la fecha.

| Fuente | Qué da | Licencia |
|---|---|---|
| Archivo histórico de [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) (ERA5, Copernicus) | Clima horario 2015-2025 de 14 municipios aguacateros: temperatura, punto de rocío, lluvia, radiación, viento y nubosidad | CC BY 4.0 |
| [NASA POWER](https://power.larc.nasa.gov/) `PRECTOTCORR` (MERRA-2 corregido con los pluviómetros de GPCP) | Lluvia mensual de referencia para corregir el sesgo de ERA5 | Dominio público |
| [ONI de NOAA CPC](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) | Fase de El Niño (≥ +0,5 °C) o La Niña (≤ −0,5 °C) de cada mes | Dominio público |

**Municipios** (`real_climate.locations`). Las zonas por variedad salen de umbrales.md 1.1 y 1.2
[POR CONFIRMAR en campo]:

- Hass en tierra fría: California, Suratá, Charta, Matanza, Mogotes y Vélez.
- Lorena, Criollo, Choquette y Booth 8 en tierra media y cálida: Charalá, Socorro, Lebrija,
  Landázuri, El Carmen de Chucurí, San Vicente de Chucurí, Rionegro y Girón.

Las altitudes salen del modelo de terreno de 90 m de Open-Meteo. Cada finca toma su municipio y
**una ventana de dos años distinta** dentro de 2015-2025. Así unas viven El Niño 2015-16, otras
la triple La Niña 2020-23 o El Niño 2023-24.

**Sobre el dato real:**

- **Altitud.** La temperatura y el punto de rocío se llevan de la altitud de la celda a la de la
  finca, con un gradiente de 0,58 °C por 100 m [PROVISIONAL].
- **Microclima.** Junto al agua la temperatura oscila menos.
- **Lluvia de la finca.** Es la de ERA5 corregida mes a mes con NASA POWER (sección 4), con un
  factor propio de la finca y ruido diario, porque las tormentas de tarde son locales.
- **Lo que ve el sistema.** El sistema ve la lluvia **cruda** de Open-Meteo, con su sesgo, porque
  eso es lo que recibirá en producción.
- **Extremos aumentados.** Se suman heladas de radiación en noches despejadas sobre ~1.900 m, más
  frecuentes con El Niño, y veranillos más largos que los registrados. El reanálisis suaviza los
  extremos y el modelo tiene que haberlos visto.

**Modo sintético.** `climate_source: synthetic` usa un generador propio, sin red. Es el que usan
las pruebas. Tiene lluvia bimodal en cadena de Markov, ENSO, sequías, olas de calor y heladas
(`simulation/weather.py`).

## 4. Calidad de los datos: lo que se midió y cómo se corrigió [MEDIDO]

**ERA5 sobrestima mucho la lluvia en el piedemonte del Macizo de Santander.** Promedio anual de
2015-2025 según el archivo de Open-Meteo, frente a NASA POWER (2015-2024):

| Municipio | ERA5 (mm/año) | NASA POWER (mm/año) | Tras la corrección (finca simulada) |
|---|---|---|---|
| California | 7.643 | 1.031 | ~1.130 |
| Suratá | 6.176 | 1.031 | ~1.030 |
| Vélez | 2.932 | 1.686 | ~1.870 |
| San Vicente de Chucurí | 2.839 | 1.237 | ~1.270 |
| Bucaramanga (referencia) | 7.164 | 1.237 | — |

- **Contraste con otras fuentes.** La normal de Bucaramanga ronda los 1.000-1.200 mm, y la zona
  Hass, 1.200-1.600 mm (umbrales.md 1.1). El modelo ECMWF IFS también sobrestima (4.164 mm en
  Bucaramanga).
- **Método.** Escalamiento lineal mensual (Teutschbein y Seibert, 2012): factor del mes = lluvia
  de NASA POWER / lluvia de ERA5, con un tope de 1,5. Conserva cuándo llueve en ERA5 (horas,
  rachas, años de ENSO) y lleva cada mes del año a la referencia. Tras la corrección, las fincas
  quedan entre 1.000 y 1.950 mm/año.
- **Consecuencia para producción.** La lluvia que Open-Meteo le dará al sistema tendrá ese
  sesgo. El modelo se entrena viendo la lluvia cruda para aprender que esos milímetros exageran.
  Lo que no debe hacerse es usar un umbral fijo de mm.

**El error real del pronóstico.** Medido con la API de corridas anteriores de Open-Meteo
(`precipitation_previous_day1`, 2024-2025) en San Vicente de Chucurí y California:

| Medida | San Vicente | California |
|---|---|---|
| Correlación diaria pronóstico a un día frente a lo que reportó después | 0,36 | 0,45 |
| Días con lluvia que el pronóstico no vio | 15 % | 21 % |
| Error logarítmico (desviación / sesgo) | 1,17 / −0,19 | 1,04 / −0,98 |

Con eso se calibra `forecast` en el YAML: error de 1,1, sesgo de −0,4 y 18 % de días sin ver.
Los «pronósticos históricos» de Open-Meteo no sirven para medir este error, porque coinciden con
su reanálisis (correlación 1,0: son las primeras horas de cada corrida). Open-Meteo no archiva la
probabilidad de lluvia, así que se modela desde la cantidad pronosticada [PROVISIONAL].

**Lo que no se pudo.** Las estaciones del IDEAM en datos.gov.co (conjunto `s54a-sgyg`) no
respondieron a consultas agregadas en más de 4 min. Con datos de estación por municipio, el
factor de corrección sería más fino que el de NASA POWER (0,5°) [POR CONFIRMAR].

## 5. Fincas, suelo y riego

**Suelos** (`sites_profile.soils`). Andisol, franco, franco-arenoso, arcilloso o arenoso. El agua
a capacidad de campo, el punto de marchitez y la saturación salen de los centros de los rangos
del cuadro 19 de FAO-56. El Andisol sale de la porosidad de umbrales.md 1.1. La textura depende
de la variedad.

**Agua cerca.** Un cuarto de las fincas es ribereña (20-200 m del agua):

- El nivel freático base baja con la distancia y sube con la lluvia de la semana.
- Si queda a menos de ~1,5 m de las raíces, hay ascenso capilar.
- Si llega a las raíces, el suelo se encharca.
- Los camellones alejan las raíces del agua y drenan más rápido (umbrales.md 1.3).

**Otros rasgos de la finca:**

- Pendiente de 0 a 60 %: escorrentía extra.
- Raíces de 40 a 60 cm.
- Kc de 0,60 en árboles jóvenes a 0,85 en adultos (FAO-56, cuadro 12).
- Goteo de 0,4 a 1,5 mm/h.

**Balance horario** (`simulation/soil.py`, FAO-56, capítulo 8, en forma horaria):

1. La lluvia se infiltra hasta la capacidad del suelo y de la pendiente.
2. El cultivo transpira `Ks · Kc · ET0`. Ks baja cuando el agotamiento pasa el agua fácilmente
   aprovechable (RAW = p · TAW, con p = 0,5 [PROVISIONAL]).
3. Drena el exceso sobre capacidad de campo.
4. Se suman el ascenso capilar y el encharcamiento.

La ET0 horaria es la de Penman-Monteith (ecuación 53 de FAO-56). **Validación:** las pruebas
reproducen dos ejemplos resueltos de FAO-56: Ra = 32,2 MJ/m²/día (ejemplo 8) y ET0 = 0,63 mm/h
(ejemplo 19). La ET0 simulada queda en 3,4-4,0 mm/día, igual que la ETc de 3-4 mm/día de
umbrales.md 1.1.

**Cómo riega cada finca hoy** (`simulation/management.py`):

| Manejo | Qué hace |
|---|---|
| `firmware` (50 %) | La histéresis **real** del prototipo v1.5 (`firmware/sensor-node/prototipo/`): se enclava con 30 % o menos y solo se suelta con 85 % o más. El firmware nuevo riega por órdenes de 1 h como máximo (`relay_guard`), así que se simula en órdenes de una hora, con un tope de 4 h de bomba al día |
| `calendar` (20 %) | Unas horas cada 2-4 días, llueva o no |
| `manual` (20 %) | El productor riega de 1 a 4 veces por semana |
| `rainfed` (10 %) | No riega |

La bomba se daña a veces (1-7 días sin riego).

## 6. Sensores con los defectos de los reales

| Sensor | Qué se simula |
|---|---|
| YL-100 | Calibración de dos puntos (umbrales.md 2.1.1): el mismo % significa distinta agua en cada suelo. Además: ganancia, desfase y curva propios de cada sonda; corrosión que lee cada vez más seco (0-15 puntos al año); sal de las abonadas que sube la lectura; lectura congelada; sonda suelta que marca 0 % (ADC 4095, que parece suelo seco). Media horaria de las lecturas de cada minuto |
| DHT22 o DHT11 (mitad y mitad; el DHT11 es el del inventario) | Sesgo de fábrica y ruido. El DHT11 tiene resolución de 1 °C y 1 % y solo mide de 20 a 90 % de humedad y desde 0 °C. A veces no responde |
| LDR | Salida digital con el umbral que dejó el potenciómetro de cada módulo |
| Nodo | Horas sin conexión: el backend no recibe nada, pero el firmware sigue leyendo y regando |

## 7. Etiqueta contrafactual

Para cada decisión (finca, hora), `simulation/labels.py` avanza el balance **sin regar** durante
24 h con el clima que de verdad ocurrió, incluida la lluvia que el pronóstico no vio.
`irrigation_recommended = 1` si el agotamiento pasa RAW en ese lapso. Es una etiqueta causal: el
resultado bajo la intervención «no regar», calculado con el mecanismo físico
([`modelos.md`](modelos.md), sección 6).

**Salvaguarda de frío.** Con la temperatura real en el umbral de helada de la variedad
(`varieties.cold_block_c`), la etiqueta es 0, como en R4. Es una regla dura y debe seguir
aplicándose fuera del modelo ([`modelos.md`](modelos.md), sección 7).

## 8. Variedades por raza

`varieties` en `irrigation.yaml` describe cada variedad por su composición racial (antillana,
guatemalteca, mexicana). El modelo recibe esa composición y el umbral de frío, **no el nombre**:

- Hass es 85 % guatemalteca y 15 % mexicana.
- Lorena y Criollo son antillanos.
- Choquette y Booth 8 son híbridos antillana × guatemalteca [POR CONFIRMAR la proporción].

Una variedad nueva se usa con solo agregarla al catálogo. Una que no esté se trata como antillana,
la más sensible al frío. En el entrenamiento, Booth 8 se deja fuera a propósito para medir si el
modelo sirve con una variedad que no vio ([`modelos.md`](modelos.md), sección 4).

## 9. Escenarios que cubre

| Escenario | Cómo entra | Columna de revisión |
|---|---|---|
| El Niño, La Niña, neutral | ONI real de cada mes | `enso_phase` |
| Veranillo o sequía | Lluvia de 30 días bajo el percentil 20 del municipio, más veranillos aumentados | `drought` |
| Ola de calor | Media diaria sobre el percentil 95 del municipio | `heatwave` |
| Helada de radiación | Noches despejadas en tierra fría | `frost` |
| Aguacero, escorrentía en ladera | Lluvia real, infiltración y pendiente | `slope_pct` |
| Finca junto a río o quebrada, freático alto, encharcamiento | Distancia al agua y freático que sube con la lluvia | `near_water` |
| Cinco texturas de suelo | Cuadro 19 de FAO-56 y Andisol | `soil_texture` |
| Cinco variedades y tres razas | Catálogo `varieties` | `variety` |
| Sonda congelada, suelta, corroída, salinizada | Fallas del YL-100 | `soil_stuck`, `soil_disconnected`, `soil_drift_pct` |
| DHT sin respuesta, nodo sin conexión | Episodios de falla | `dht_dropout`, `node_offline` |
| Bomba dañada | Días sin riego aunque se pida | `pump_failure` |
| Pronóstico errado y sesgo de Open-Meteo | Error medido (sección 4) | — |
| Manejo de la finca | Firmware v1.5, calendario, manual o sin riego | `management` |

Las columnas de revisión **no son features**: sirven para medir el modelo por escenario.

## 10. Cómo correrlo

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.climate_sources    # una vez, ~15 min
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.simulated_dataset  # ~10 s
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.simulated_dataset --climate synthetic  # sin red
```

Sale `ml/data/processed/irrigation/simulated-v2.csv.gz` (120.000 decisiones de 60 fincas) con un
resumen `.json` y la tabla de fincas `-sites.csv`. Todo es reproducible con la semilla 42.

## 11. Límites y pendientes

- **Supuestos sin fuente local** [PROVISIONAL]: p = 0,5, capacidad de infiltración y drenaje por
  textura, ascenso capilar, gradiente térmico, frecuencia de fallas y error de la ET0 de Open-Meteo.
  Están en el YAML y se recalibran con datos reales.
- **Lluvia.** La corrección con NASA POWER es gruesa (0,5°). San Vicente queda en ~1.270 mm,
  por debajo de los 1.500-2.500 mm de Finagro. Hace falta contrastar con estaciones del IDEAM.
- **Lo que el simulador no modela:** la floración inducida por déficit en Lorena (umbrales.md
  2.1), Phytophthora, el pH, el viento como daño, la nutrición ni la calidad del agua.
- **Es una simulación.** La evidencia fuerte llega con el entorno controlado y el piloto. Allí el
  simulador sirve de punto de partida, y sus parámetros se ajustan hasta reproducir las lecturas
  medidas (`modelos.md`, sección 8).
