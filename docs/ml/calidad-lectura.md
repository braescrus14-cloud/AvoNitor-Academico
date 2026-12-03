# Calidad de la lectura: el detector `quality`

Primera tarea del [ADR 0013](../arquitectura/decisiones/0013-ml-supervisor-de-los-datos.md):
revisar si una lectura es creíble, no solo si está vieja. **Avisa; no decide sobre la válvula ni
reemplaza a las reglas fijas.**

- **Dónde vive:**
  - el detector está en `services/inference/src/avonitor_inference/reading_quality.py` y lo
    sirve `POST /v1/reading-quality/check` ([README de la inferencia](../../services/inference/README.md));
  - la evaluación está en `ml/src/avonitor_ml/tasks/reading_quality/`. `ml/` importa el
    detector, así que hay una sola copia.

## Cómo se usa

- **Revisión:** cada recomendación de riego, cada 30 min, manda al detector las últimas 72 h de
  su misma serie y guarda la revisión con la versión en `recommendations.quality`.
- **Riego automático:** con la sonda del suelo pegada, suelta o saturada, no arranca. El manual
  sigue disponible.
- **Alertas:** el ingestor, en su revisión de cada 60 s, crea una alerta `anomaly` (tipo «Modelo») por cada hallazgo
  nuevo, una vez por episodio. Dice qué revisar en campo.
- **«¿Fue correcta?»:** en la web, quien vea la finca responde en el detalle de la alerta
  (`POST /alerts/{id}/feedback`). Esas respuestas son las etiquetas para medir el detector en el
  piloto.

## Qué es y qué no es

Es una **base estadística por nodo**, no un modelo entrenado. No hay fallas reales etiquetadas
con qué entrenar uno (ADR 0013). Mira la serie horaria del nodo, la misma que recibe el modelo de
riego, y dice qué está mal en la última hora:

| Revisión | Qué la dispara | Severidad |
|---|---|---|
| `soil_stuck` | El mismo valor exacto, ni 0 ni 100 %, en 6 horas seguidas | warning |
| `soil_disconnected` | 0 % durante 2 horas, después de caer de golpe desde el 5 % o más, o desde la primera lectura del nodo (ADC en 4095) | warning |
| `soil_saturated` | 100 % durante 24 horas: calibración húmeda o sonda en agua | warning |
| `soil_jump` | 20 puntos o más en una hora sin lluvia (≥ 1 mm) ni riego en esa hora o la anterior. No cuenta si la hora anterior tuvo alguna lectura en 0 % o en 100 %, ni una caída con alguna lectura en 0 %: es la sonda que se soltó o se conectó | info |
| `light_never` | Ninguna luz en las horas de 10 a 14 (hora de Colombia) de 48 h, con 6 o más horas con dato | info |
| `light_at_night` | Luz en todas las horas de 0 a 4 de 48 h, con 6 o más horas con dato | info |
| `air_sensor_missing` | 3 horas seguidas con suelo, pero sin temperatura ni humedad | info |

Los umbrales son **[PROVISIONAL]**: salen de la simulación y se ajustan con el piloto.

El «riego» de `soil_jump` es el de la serie horaria del core: una orden aceptada por la válvula
o un riego a mano registrado (`hand_waterings`, manguera o regadera); un riego a mano
registrado explica una subida del suelo como cualquier otro riego.

## Cómo se midió

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.reading_quality.evaluate
```

- **Simulación:** la del modelo de riego ([`simulacion.md`](simulacion.md)), con clima
  sintético, 40 nodos y 365 días (`ml/configs/reading_quality.yaml`).
- **Fallas que ya simulaba:** la sonda pegada o suelta y el DHT sin responder, con su verdad
  hora por hora.
- **Fallas inyectadas después** con otra semilla, para no cambiar el dataset del modelo de
  riego: la saturación, los saltos y la LDR que no ve la luz o que la ve de noche.
- **Cómo se cuenta:**
  - **detectado:** el episodio tiene al menos una detección mientras dura o hasta 3 h después;
  - **falsa alarma:** una detección sin ninguna falla real cerca;
  - **confusión:** una detección durante otra falla. No es falsa alarma, pero dice que la
    revisión también se dispara por otra causa.

Resultado de `quality-0.1.0` (semilla 7; `quality-0.1.1` da lo mismo, medido, porque la simulación no
manda el mínimo ni el máximo de la hora):

| Revisión | Episodios | Detectados | Demora mediana | Falsas alarmas | Por nodo y día | Confusiones |
|---|---:|---:|---:|---:|---:|---:|
| `soil_stuck` | 40 | 100% | 4 h | 0 | 0,000 | 0 |
| `soil_disconnected` | 11 | 100% | 1 h | 0 | 0,000 | 0 |
| `soil_saturated` | 88 | 95% | 23 h | 0 | 0,000 | 0 |
| `soil_jump` | 225 | 94% | 0 h | 0 | 0,000 | 73 |
| `light_never` | 95 | 93% | 38 h | 0 | 0,000 | 0 |
| `light_at_night` | 30 | 93% | 38 h | 0 | 0,000 | 0 |
| `air_sensor_missing` | 66 | 98% | 2 h | 0 | 0,000 | 0 |

- **Otras semillas** (11, 23 y 99): detecta entre el 85 % y el 100 % de cada falla, sin falsas
  alarmas.
- **La primera versión de `soil_disconnected`** contaba cualquier 0 %. Con las semillas 23 y 99
  dio 78 y 105 falsas alarmas al año: eran suelos muy secos que bajan a 0 % poco a poco. Por eso
  ahora exige la caída de golpe.
- **Lo que no se detecta es por diseño:** la falla que dura menos que su ventana (una saturación
  de menos de 24 h o una LDR dañada menos de dos días), o la que empieza con el nodo sin
  conexión.
- **Las confusiones de `soil_jump`** son el salto al empezar o terminar otra falla, por ejemplo
  de 45 % a 100 %. Es real, pero lo explica la otra revisión.
- **El salto se mide con la lectura más baja y la más alta de cada hora**
  (`soil_moisture_min_pct`, `soil_moisture_max_pct`), no solo con el promedio. El 25-11, en
  `nodo-esp32-001`, la sonda suelta se conectó a mitad de hora en suelo regado: 6 lecturas en
  0 % y 15 en 100 % promediaron 71,4 %, y la hora siguiente 100 %. Con solo los promedios salía
  un salto de 71,4 % a 100 % que nunca se midió. La simulación de `ml/` no manda el mínimo ni el
  máximo, así que sus resultados no cambian.

## Límites: lo que estos números no dicen

- **La evaluación es en parte circular.** El detector se diseñó conociendo cómo se inyectan las
  fallas, así que mide que funciona con esas fallas, no con las de campo. Tampoco hay lecturas
  reales de los nodos con qué medirlo: las del laboratorio del 21-11 no están en este repositorio.
- **El piloto es la medida real.** Cada alerta del detector lleva el botón «¿Fue correcta?»
  (ADR 0013), y esas respuestas son las etiquetas que hoy faltan.
- **Casos de campo que la simulación no tiene** y pueden dar falsas alarmas:
  - un suelo seco de verdad que la calibración lleva a 0 % de golpe;
  - un día muy nublado que no pasa el umbral de la LDR en ninguna hora de 10 a 14;
  - un encharcamiento real de más de un día, que se ve como saturado.

  En los tres casos el aviso sigue siendo útil: revisar la calibración o el lugar del sensor.

## Validación del riego (tarea 2): no se puede con la sonda actual

La tarea 2 del ADR 0013 pide comparar cuánto debió subir la humedad tras un riego con cuánto
subió, para detectar la válvula que no abre o la manguera rota. Se midió con la misma simulación
(30 nodos × 365 días) y **no se incluye en `quality-0.1.0`**:

- **Un riego típico** (unos 4 mm en 4 h, por goteo) mueve muy poco la lectura del YL-100.
  Sumado a toda la zona de raíces, eso es menos de un punto de humedad.
  - Subida de la lectura en las 3 h siguientes: mediana de **2,0 puntos** con agua, y de
    **1,1 puntos** sin agua, solo por el ruido de la sonda.
  - Detectar la mitad de los riegos sin agua marcaría como fallidos entre el 26 % y el 50 % de
    los riegos reales, según el umbral.
- **Promediar la respuesta de varios riegos seguidos**, como ocurre con una válvula dañada, no
  alcanza. Con 6 riegos detecta el 76 % de las válvulas rotas, pero marca el 16 % de los grupos
  de riegos reales.

Para validar el riego hace falta medir el agua directamente: un caudalímetro (RF-14 lo deja como
opcional), el nivel de la fuente medido después de cada riego (dominio `water`) o una sonda junto
al gotero. Con alguno de esos datos la tarea 2 vuelve a ser viable.

## Pendiente de las otras tareas del ADR 0013

- **Nodo en riesgo (3):** la caída de la señal y los huecos cada vez más seguidos. La simulación
  no modela la señal (`rssi_dbm`) ni las lecturas perdidas dentro de la hora, así que no hay con
  qué medirla sin inventar.
- **Confianza de la recomendación (4):** la primera parte ya funciona: con la sonda del suelo en
  falla el riego automático no arranca. Falta la confianza ante datos que el modelo de riego nunca
  vio.
- **Agrupar alertas (5):** necesita primero las alertas del piloto.
