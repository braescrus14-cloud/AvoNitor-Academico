# Servicio de inferencia (`services/inference`)

Sirve los modelos entrenados en [`ml/`](../../ml/README.md) detrás de una API HTTP
interna. El núcleo lo consulta con `avonitor_core.integrations.inference`. Está aparte
porque tiene otras dependencias (scikit-learn y pandas hoy, PyTorch para visión mañana) y puede
necesitar un servidor con GPU sin mover el resto. No conoce la base ni el core, y no importa
`avonitor_ml` (`AGENTS.md`).

```bash
# Desde la raíz, con el modelo copiado en ml/models/irrigation/irrigation-0.2.0 (no va en git)
IRRIGATION_MODEL_DIR=ml/models/irrigation/irrigation-0.2.0 \
  uv run --package avonitor-inference fastapi dev services/inference/src/avonitor_inference/main.py --port 8100
```

| Endpoint | Qué hace |
|---|---|
| `GET /health` | `{"status": "ok", "irrigation_model": "irrigation-0.2.0", "quality_model": "quality-0.1.1"}`; sin modelo de riego, `"sin modelo"` |
| `POST /v1/irrigation/predict` | Riego recomendado o no para la última hora de la serie de un nodo |
| `POST /v1/reading-quality/check` | Qué está mal en las lecturas del nodo en la última hora (detector `quality`, ADR 0013) |
| `POST /v1/pests/detect` | (futuro) Detección de plagas en imágenes |

## Modelo de riego

Al arrancar carga la carpeta de `IRRIGATION_MODEL_DIR` (`model.joblib` y `metadata.json`, como
los exporta `ml/`; en Compose, `/models/irrigation/irrigation-0.2.0`). Comprueba que
`metadata.json` traiga `feature_config` (ver [`ml/models/README.md`](../../ml/models/README.md)),
que las features que calcula este servicio sean exactamente `metadata.features` y en el mismo
orden, y avisa en el log si la versión de scikit-learn no es la de `metadata.scikit_learn` (el
`uv.lock` del workspace es uno solo, así que la inferencia usa la misma que `ml/`). Si falta la
variable, la carpeta o algo de lo anterior, el servicio arranca igual: `/health` dice
`"sin modelo"` y la predicción responde `503` con el motivo.

### `POST /v1/irrigation/predict`

El core envía la serie horaria **cruda** de un nodo y la inferencia calcula las 38 features con
una copia fiel de `hourly_features.py` y `serving.py` de `ml/` (`irrigation_features.py` e
`irrigation_series.py`). Una prueba de `ml/` (`tests/tasks/irrigation/test_inference_parity.py`)
exige que las dos den exactamente lo mismo; un cambio en `ml/` se copia aquí en el mismo PR. Lo
que significa cada columna está en [`docs/ml/modelos.md`](../../docs/ml/modelos.md), sección 7.1.

```json
{
  "variety": "hass",
  "hours": [
    {"hour": "2026-11-19T13:00:00Z",
     "soil_moisture_pct": 41.2, "air_temperature_c": 22.0, "air_humidity_pct": 70.0,
     "light_detected": 0.75,
     "rain_mm": 0.4, "et0_mm": 0.12,
     "forecast_24h_mm": 3.1, "precipitation_probability_pct": 40.0,
     "weather_missing": false, "irrigated": false}
  ]
}
```

- `hours`: de 1 a 2000 filas en orden ascendente y sin repetir; la última es la hora que se
  decide. Hacen falta 721 (30 días y una hora) para que las features de 30 días salgan
  completas; con menos se responde igual y esas quedan `null`. Del primer al último `hour` no
  puede haber más de 2000 h, para que la serie rellenada tampoco pase de 2000 filas.
- `hour`: hora en punto en UTC, con `Z` u offset (`2026-11-19T08:00:00-05:00` es la misma hora).
  Se pasa a hora local de Colombia para `hour_*` y `season_*`.
- Todos los campos van en cada fila; `null` es un dato que no llegó. Una hora que falta entre la
  primera y la última se rellena como fila sin datos, sin clima (`weather_missing`) y sin riego.
- `light_detected`: fracción de las lecturas de la hora que vieron luz (0 a 1). Cuenta como hora
  con luz desde la mitad (`>= 0.5`), el mismo criterio de la sección 7.1.
- Rangos: suelo, humedad y probabilidad de 0 a 100; lluvia, ET0 y pronóstico `>= 0`.
- `variety`: `crops.variety`. `null` o una que no esté en el catálogo usa `unknown_variety`.

Respuesta `200`:

```json
{"model_version": "irrigation-0.2.0", "irrigation_recommended": true, "probability": 0.83,
 "threshold": 0.21, "features": {"soil_moisture_pct": 41.2, "soil_moisture_p95_30d_pct": null}}
```

`features` trae las 38, en el orden de `metadata.features` (`null` donde son `NaN`), para que el
core las guarde en `recommendations.inputs`. `irrigation_recommended` es
`probability >= threshold`.

Errores: `422` si la petición no cumple lo anterior (`detail` dice dónde y por qué, sin repetir el
valor recibido) y `503` si no hay modelo (`{"detail": "Modelo de riego no disponible: …"}`).

## Calidad de la lectura

### `POST /v1/reading-quality/check`

Recibe la misma serie de `POST /v1/irrigation/predict`, sin `variety` (con 72 h alcanza), y
responde qué revisiones del detector `quality` se cumplen en la última hora: sonda del suelo
pegada, suelta o saturada, salto imposible, LDR que no ve la luz o que la ve de noche, y sensor
del aire sin responder. No necesita modelo cargado: siempre responde. Una hora que falte entre la
primera y la última cuenta como no llegada.
Cada hora puede traer además `soil_moisture_min_pct` y `soil_moisture_max_pct` (la lectura más
baja y la más alta del suelo en la hora; el core las manda desde `quality-0.1.1`): con ellas, una
sonda que se soltó o se conectó a mitad de hora no se confunde con un salto. Si faltan, se usa el
promedio.

```json
{
  "model_version": "quality-0.1.1",
  "hour": "2026-11-23T14:00:00Z",
  "findings": [
    {"check": "soil_stuck", "severity": "warning",
     "evidence": {"hours": 8, "soil_moisture_pct": 43.2}}
  ]
}
```

`evidence` trae los números en que se basa el hallazgo, para mostrarlos con la alerta. Qué mide
cada revisión, sus umbrales y cómo se midieron con la simulación de `ml/` están en
[`docs/ml/calidad-lectura.md`](../../docs/ml/calidad-lectura.md). El detector vive solo aquí
(`reading_quality.py`); `ml/` lo importa para evaluarlo, así que no hay copia que vigilar.
