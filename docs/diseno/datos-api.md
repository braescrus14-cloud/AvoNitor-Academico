# Datos que necesita la web

Endpoints que usan las pantallas de [`pantallas.md`](pantallas.md), implementados en los
routers de `services/api` y base de los datos simulados de `apps/web`. La referencia generada
es el OpenAPI de la API (`/docs`); este archivo se actualiza en el mismo PR que cambie un
endpoint.

Convenciones de [`docs/api/README.md`](../api/README.md): todo bajo `/api/v1`, fechas ISO
8601 en UTC, unidades del Sistema Internacional, errores `{"detail": "..."}`. Todas las
rutas, salvo `POST /auth/login`, piden `Authorization: Bearer <access_token>`.

## Resumen

| Método | Ruta | Pantalla | Dominio |
|---|---|---|---|
| `POST` | `/auth/login` | Inicio de sesión | `auth` |
| `GET` | `/auth/me` | Al abrir la web con una sesión guardada | `auth` |
| `POST` | `/auth/password` | Cambio de la contraseña temporal (y de la propia) | `auth` |
| `GET` | `/farms` | Nodos y finca | `farms` |
| `GET` | `/devices` | Panel, Nodos y finca, selectores de nodo | `devices` |
| `POST` | `/farms` | Sistema › Fincas y nodos (solo `admin`) | `farms` |
| `PATCH` | `/farms/{farm_id}` | Sistema › Fincas y nodos (solo `admin`) | `farms` |
| `GET` | `/farms/{farm_id}/plots` | Sistema › Fincas y nodos | `farms` |
| `POST` | `/farms/{farm_id}/plots` | Sistema › Fincas y nodos (solo `admin`) | `farms` |
| `PATCH` | `/farms/{farm_id}/plots/{plot_name}` | Sistema › Fincas y nodos (solo `admin`) | `farms` |
| `DELETE` | `/farms/{farm_id}/plots/{plot_name}` | Sistema › Fincas y nodos (solo `admin`) | `farms` |
| `GET` | `/farms/{farm_id}/features` | Mapa de la finca, Sistema › Levantamiento | `farms` |
| `POST` | `/farms/{farm_id}/features` | Sistema › Levantamiento (`admin` y `technician`) | `farms` |
| `PATCH` | `/farms/{farm_id}/features/{feature_id}` | Sistema › Levantamiento (`admin` y `technician`) | `farms` |
| `DELETE` | `/farms/{farm_id}/features/{feature_id}` | Sistema › Levantamiento (`admin` y `technician`) | `farms` |
| `POST` | `/devices` | Sistema › Fincas y nodos (`admin` y `technician`) | `devices` |
| `PATCH` | `/devices/{node_id}` | Sistema › Fincas y nodos (`admin` y `technician`) | `devices` |
| `POST` | `/devices/{node_id}/connection-code` | Sistema › Conectar nodo (`admin` y `technician`) | `devices` |
| `GET` | `/devices/{node_id}/connection-check` | Sistema › Conectar nodo (`admin` y `technician`) | `devices` |
| `GET` | `/weather/today` | Panel | `weather` |
| `GET` | `/weather/hours` | Mapa 3D de la consola, Sistema › Servicio climático | `weather` |
| `GET` | `/weather/forecast` | Sistema › Servicio climático | `weather` |
| `GET` | `/telemetry/history` | Histórico | `telemetry` |
| `GET` | `/telemetry/recent` | Panel, Riego, Histórico (en vivo) | `telemetry` |
| `GET` | `/telemetry/manual-readings` | Registro de pH | `telemetry` |
| `POST` | `/telemetry/manual-readings` | Registro de pH | `telemetry` |
| `GET` | `/telemetry/soil-calibration` | Ficha del nodo (pieza Suelo) | `telemetry` |
| `PUT` | `/telemetry/soil-calibration` | Ficha del nodo, solo `admin`: ajuste a mano | `telemetry` |
| `DELETE` | `/telemetry/soil-calibration` | Ficha del nodo, solo `admin`: volver al ajuste automático | `telemetry` |
| `GET` | `/irrigation/recommendations/latest` | Panel, Riego | `irrigation` |
| `GET` | `/irrigation/nodes/{node_id}` | Riego | `irrigation` |
| `POST` | `/irrigation/nodes/{node_id}/commands` | Riego | `irrigation` |
| `PATCH` | `/irrigation/nodes/{node_id}/settings` | Riego | `irrigation` |
| `GET` | `/irrigation/commands` | Riego | `irrigation` |
| `GET` | `/irrigation/hand-waterings` | Riego (registro del nodo) | `irrigation` |
| `POST` | `/irrigation/hand-waterings` | Riego («Registrar riego a mano») | `irrigation` |
| `DELETE` | `/irrigation/hand-waterings/{id}` | Riego (registro del nodo) | `irrigation` |
| `GET` | `/water/pumps` | Riego | `water` |
| `POST` | `/water/pumps` | Riego, Sistema (solo `admin`) | `water` |
| `PATCH` | `/water/pumps/{pump_id}` | Riego, Sistema (solo `admin`) | `water` |
| `POST` | `/water/pumps/{pump_id}/levels` | Riego | `water` |
| `GET` | `/water/pumps/{pump_id}/history` | Riego | `water` |
| `GET` | `/alerts` | Panel, Alertas | `alerts` |
| `POST` | `/alerts/displayed` | Panel, Alertas (al mostrar alertas nuevas) | `alerts` |
| `PATCH` | `/alerts/{alert_id}` | Alertas | `alerts` |
| `POST` | `/alerts/{alert_id}/feedback` | Alertas (las del modelo) | `alerts` |
| `GET` | `/alerts/rules` | Alertas | `alerts` |
| `PATCH` | `/alerts/rules/{rule_id}` | Alertas (solo `admin` [PROVISIONAL]) | `alerts` |
| `GET` | `/analysis/runs` | Análisis | `irrigation` |
| `POST` | `/analysis/runs` | Análisis | `irrigation` |
| `GET` | `/analysis/model` | Análisis | `irrigation` |
| `GET` | `/reports` | Reportes | `reports` |
| `POST` | `/reports` | Reportes | `reports` |
| `GET` | `/reports/{report_id}` | Detalle de reporte | `reports` |
| `GET` | `/reports/{report_id}/csv` | Detalle de reporte (descarga) | `reports` |
| `GET` | `/datasets/irrigation` | Histórico (descarga del dataset en CSV) | `irrigation` |
| `GET` | `/users` | Sistema › Usuarios (solo `admin`) | `auth` |
| `POST` | `/users` | Sistema › Usuarios (solo `admin`) | `auth` |
| `PATCH` | `/users/{user_id}` | Sistema › Usuarios (solo `admin`) | `auth` |
| `PUT` | `/users/{user_id}/farms` | Sistema › Usuarios (solo `admin`) | `auth` |
| `DELETE` | `/users/{user_id}` | Sistema › Usuarios (solo `admin`) | `auth` |
| `GET` | `/system/sensors` | Sistema › Sensores (`admin` y `technician`) | `devices` |
| `GET` | `/system/kit-catalog` | Sistema › Sensores, kit del nodo (`admin` y `technician`) | `devices` |
| `GET` | `/system/kits` | Sistema › Sensores, kit del nodo (`admin` y `technician`) | `devices` |
| `PUT` | `/system/kits/{node_id}` | Sistema › Sensores, kit del nodo (`admin` y `technician`) | `devices` |
| `GET` | `/system/weather-service` | Sistema › Servicio climático (`admin` y `technician`) | `weather` |
| `POST` | `/system/weather-service/check` | Sistema › Servicio climático (`admin` y `technician`) | `weather` |

---

## Autenticación

### `POST /auth/login`

```json
// Petición
{ "email": "agricultor@finca.co", "password": "••••••••" }

// 200
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "user": { "id": 1, "name": "Ana Pérez", "email": "agricultor@finca.co", "role": "farmer" },
  "password_change_required": false
}
```

`401` con `{"detail": "Credenciales inválidas"}`, igual si el correo no existe, si la
contraseña no coincide o si el usuario está desactivado. El `id` es un UUID.

**Contraseña temporal (P-27):** un usuario `invited` entra con la contraseña temporal que le
entregó el administrador, y la respuesta trae `password_change_required: true`. Con ese token
solo sirven `GET /auth/me` y `POST /auth/password`; el resto de rutas responde `403` con
`{"detail": "Cambie la contraseña temporal antes de continuar"}` hasta que la cambie.

El token es un JWT `HS256` que dura `API_TOKEN_TTL_MIN` minutos (8 h por defecto, nunca
más de 24 h). Con un token que falta, está alterado o vencido, o cuyo usuario ya no puede
entrar (borrado o desactivado), toda ruta protegida responde `401` con
`{"detail": "Sesión inválida o vencida"}` y `WWW-Authenticate: Bearer`. Los `422` nunca
devuelven el valor enviado (`input`), para no reflejar una contraseña.

En todo `422`, `msg` está en español con el campo delante, listo para mostrarlo; `type` y
`loc` quedan como los da Pydantic:

```json
{
  "detail": [
    {
      "type": "too_short",
      "loc": ["body", "password"],
      "msg": "Contraseña: debe tener al menos 8 caracteres",
      "ctx": { "field_type": "Value", "min_length": 8, "actual_length": 5 }
    }
  ]
}
```

Un campo sin nombre en pantalla se nombra como en la API (`farm_id: no se esperaba este
campo`). Los mensajes de los validadores del core ya vienen en español y se dejan tal cual.

### `GET /auth/me`

Devuelve el `user` del token (los mismos campos que el inicio de sesión, más `status` y
`last_login_at`). Sirve para comprobar que la sesión guardada sigue viva y, con
`status: "invited"`, que todavía falta cambiar la contraseña temporal.

### `POST /auth/password`

```json
{ "current_password": "••••••••", "new_password": "••••••••" }
```

`200` con el usuario, ya `active` si era `invited`; el token sigue sirviendo. `400` si
`current_password` no coincide o si `new_password` es igual; `422` si `new_password` tiene
menos de 8 caracteres o más de 128.

El rol define la navegación:

| `role` | Usuario | Ve |
|---|---|---|
| `farmer` | Administrador agrícola | Supervisión del cultivo: panel, histórico, riego, alertas, análisis, reportes, finca y pH |
| `admin` | Administrador del sistema | Todo lo anterior más **Sistema**: usuarios, sensores y servicio climático |
| `technician` | Técnico de mantenimiento [PROVISIONAL] | Lo del administrador agrícola en todas las fincas, riego a mano incluido (confirmado el 2026-11-28), y, de **Sistema**, el alta, la edición y la conexión de nodos, los sensores y su kit, el levantamiento y el servicio climático |

Las rutas de **Sistema** responden `403` a un `farmer`; la web además oculta la sección. Al
`technician` le responden `403` las de usuarios, fincas y lotes, bombas, reglas de alerta, los
ajustes de riego de RF-20 y la calibración de la sonda (`modelo-datos.md` §12).

## Finca y nodos

### `GET /farms`

Un `admin` o un `technician` ve todas las fincas; un `farmer`, solo las que tiene asignadas
(`farm_users`).

```json
[
  {
    "id": "finca-uts",
    "name": "Finca UTS",
    "municipality": "Piedecuesta, Santander",
    "latitude": 7.0811,
    "longitude": -73.0498
  }
]
```

### `GET /devices`

Un elemento por nodo activo de las fincas que ve el usuario. Une el último `node-status.v1`
y la última `telemetry.v2`. Con `?farm_id=finca-uts` devuelve solo los nodos de esa finca;
responde `404` si la finca no existe o el usuario no la tiene asignada, sin distinguir los
dos casos.

```json
[
  {
    "node_id": "nodo-01",
    "farm_id": "finca-uts",
    "name": "Nodo 01",
    "lot": "Lote norte",
    "latitude": 7.0813,
    "longitude": -73.0501,
    "online": true,
    "last_seen_at": "2026-10-07T14:30:00Z",
    "firmware_version": "0.1.0",
    "valve_open": false,
    "rssi_dbm": -67,
    "latest_reading": {
      "ts": "2026-10-07T14:30:00Z",
      "stale": false,
      "soil_moisture_pct": 38.5,
      "air_temperature_c": 24.1,
      "air_humidity_pct": 71.0,
      "light_detected": true,
      "sensors": { "soil_moisture_1_pct": 37.9, "soil_moisture_2_pct": 39.1 }
    }
  }
]
```

| Campo | Origen |
|---|---|
| `online`, `firmware_version`, `valve_open` | `node-status.v1` (el LWT pone `online: false`). Sin ningún estado, `online` es `false` |
| `last_seen_at` | Recepción más reciente de una lectura válida o de un estado en línea; el LWT no cuenta |
| `latest_reading.*`, `rssi_dbm` | Última `telemetry.v2` del nodo |
| `latest_reading.stale` | Core: `true` si la lectura tiene más de 5 min (RF-08, `STALE_READING_AFTER`) |
| `name`, `lot`, `latitude`, `longitude` | Registro del nodo en `devices`/`farms`. `latitude` y `longitude` son `null` si el nodo se registró solo con su primera telemetría y nadie lo ha ubicado; la web lo dibuja alrededor de la finca |

`latest_reading` es `null` si el nodo nunca ha enviado datos. Cualquier variable puede
venir `null` si el sensor falló en esa lectura.

### Alta de fincas, lotes y nodos (solo `admin`; los nodos, también `technician`)

Lo mismo que el comando `avonitor-farm` (`avonitor_core.farm_setup`), desde la web. Al
`farmer` le responde `403`; al `technician`, solo en fincas y lotes. Los identificadores `id` y `node_id` son los de los tópicos MQTT
(minúsculas, números y guiones, como `finca-uts` y `nodo-01`) y tienen que coincidir con los
que se configuran en el portal del nodo.

```json
// POST /farms → 201 con la finca como en GET /farms; 409 si el id ya existe
{ "id": "finca-norte", "name": "Finca Norte", "municipality": "Lebrija, Santander",
  "latitude": 7.11, "longitude": -73.22 }

// PATCH /farms/{farm_id} → 200 con la finca; solo lo que viene cambia. El id (el de los
// tópicos) no se cambia: 422 si viene. 404 si la finca no existe
{ "name": "Finca Norte", "municipality": "Lebrija, Santander", "latitude": 7.12 }

// POST /farms/{farm_id}/plots → 201; 404 sin la finca, 409 si ya tiene ese lote
{ "name": "Lote sur", "area_ha": 1.5, "variety": "Hass" }

// PATCH /farms/{farm_id}/plots/{plot_name} → 200 con el lote; solo lo que viene cambia.
// Una variedad distinta se guarda como resiembra con la fecha del día (la anterior queda en
// el historial). 404 sin la finca o el lote, 409 si ya tiene un lote con el nombre nuevo
{ "name": "Lote bajo", "area_ha": 1.8, "variety": "Lorena" }

// DELETE /farms/{farm_id}/plots/{plot_name} → 204, con sus cultivos. 409 si tiene nodos
// (también retirados: su historial dice dónde midieron) o lecturas de pH; 404 sin el lote

// POST /devices → 201 con node_id, farm_id, name y lot; 404 sin la finca o el lote,
// 409 si la finca ya tiene ese nodo, 422 si llega una sola coordenada
{ "farm_id": "finca-norte", "plot": "Lote sur", "node_id": "nodo-07", "name": "Nodo 07",
  "latitude": 7.1102, "longitude": -73.2207 }

// PATCH /devices/{node_id}?farm_id= → 200 con node_id, farm_id, name y lot; solo lo que
// viene cambia. El node_id (el del tópico) no se cambia: 422 si viene, o si llega una sola
// coordenada. 400 si la finca del nodo no tiene ese lote o si el node_id se repite en varias
// fincas y falta farm_id; 404 si el nodo no existe o es de una finca ajena
{ "name": "Nodo del pozo", "plot": "Lote norte", "latitude": 7.1103, "longitude": -73.2208 }
```

Una finca nueva arranca con las reglas de alerta por defecto (`domains/alerts/defaults.py`).
`area_ha`, `variety` y las coordenadas del nodo son opcionales; la variedad la usa el modelo.
`GET /farms/{farm_id}/plots` lista los lotes con su variedad a quien ve la finca (`404` si no).
Asignar una finca a un agricultor se hace en Sistema › Usuarios.

### Conectar un nodo (`admin` y `technician`, [ADR 0014](../arquitectura/decisiones/0014-codigo-de-conexion-del-nodo.md))

```json
// POST /devices/{node_id}/connection-code?farm_id=finca-uts → 200, con Cache-Control: no-store.
// Cada llamada da una contraseña NUEVA (no se guarda en AvoNitor): se escribe en el broker con
// `username` y el código se pega en el portal del nodo. 404 sin la finca o el nodo; 503 si el
// servidor no tiene NODE_MQTT_HOST (o NODE_MQTT_CA_CERT con el puerto 8883)
{ "node_id": "nodo-01", "farm_id": "finca-uts", "username": "nodo-01",
  "password": "Xq3…32 caracteres", "broker_host": "avonitor.emqxsl.com", "broker_port": 8883,
  "tls": true, "code": "AVN1.YXZvbml0b3IuZW1xeHNsLmNvbQo4ODgzCm5v…",
  "prepared_at": "2026-11-24T15:00:00Z" }

// GET /devices/{node_id}/connection-check?farm_id=finca-uts&since=2026-11-24T15:00:00Z → 200.
// Con `since` solo cuenta lo que llegó después (sin él, los últimos 5 min). `status` y el de
// cada paso: ok | waiting | problem. Pasos: server, reading, sensors, signal
{ "node_id": "nodo-01", "status": "waiting", "last_seen_at": "2026-11-24T15:01:10Z",
  "rssi_dbm": null,
  "steps": [
    { "key": "server", "label": "Conexión con el servidor", "status": "ok",
      "detail": "El nodo está conectado al servidor de AvoNitor." },
    { "key": "reading", "label": "Primera lectura", "status": "waiting",
      "detail": "El nodo mide cada minuto. Si no llega en 2 min, …" },
    { "key": "sensors", "label": "Sensores", "status": "waiting",
      "detail": "Se revisan con la lectura." },
    { "key": "signal", "label": "Señal Wi-Fi", "status": "waiting",
      "detail": "Se mide con la lectura." } ] }
```

El código es `AVN1.` + base64url sin relleno de `host`, `puerto`, `usuario`, `contraseña`,
`id de la finca`, `id del nodo` y el PEM de la CA (vacío sin TLS), separados por saltos de línea.
Un descarte del ingestor después de `since` pone `reading` en `problem` con el motivo.

### Levantamiento de la finca

Lo que se marca en campo con el GPS del celular
([ADR 0012](../arquitectura/decisiones/0012-levantamiento-y-geometria-de-la-finca.md)): el
lindero, el contorno de cada lote, la fuente de agua, las tuberías, las válvulas, las hileras, los
árboles, los sitios de los nodos y referencias. Lo ve quien ve la finca (`404` si no); lo marca,
corrige y borra un `admin` o un `technician`. `geometry` es GeoJSON en `[longitud, latitud]`.

| `kind` | Figura | Notas |
|---|---|---|
| `boundary` | `Polygon` | Uno por finca, sin `plot` |
| `plot` | `Polygon` | Contorno de un lote; uno por lote, `plot` obligatorio. Su área pasa a `area_ha` del lote |
| `water_source`, `valve`, `tree` | `Point` | |
| `node_site` | `Point` | `node` (opcional) dice qué nodo va ahí: uno por nodo, y el sitio queda en el lote del nodo |
| `main_line`, `lateral_line`, `tree_row` | `LineString` | `tree_row` con `properties.spacing_m` da `tree_count` |
| `landmark` | Cualquiera | Casa, camino, quebrada |

```json
// POST /farms/{farm_id}/features → 201 con el elemento como en GET. 404 sin la finca, el lote o
// el nodo; 409 si ya tiene lindero, el lote ya tiene contorno o el nodo ya tiene sitio; 422 si la
// figura no es válida o no es la de su tipo, o si `node` va en algo que no es un sitio de nodo
// (el detalle dice por qué)
{ "kind": "tree_row", "plot": "Lote sur", "name": "Hilera 3",
  "geometry": { "type": "LineString", "coordinates": [[-73.0498, 7.0811], [-73.0495, 7.0811]] },
  "properties": { "spacing_m": 7 }, "accuracy_m": 4.2, "captured_at": "2026-11-23T14:05:00Z" }

// GET /farms/{farm_id}/features → 200, lista; cada elemento con lo que se calcula
{ "id": "6f1c…", "kind": "tree_row", "name": "Hilera 3", "plot": "Lote sur", "node": null,
  "geometry": { … }, "properties": { "spacing_m": 7.0 }, "accuracy_m": 4.2,
  "captured_at": "2026-11-23T14:05:00Z", "updated_at": "2026-11-23T14:05:02Z",
  "area_ha": null, "length_m": 33.1, "tree_count": 5,
  "warnings": ["Se sale del lote Lote sur"] }

// PATCH /farms/{farm_id}/features/{feature_id} → 200; geometry, name, properties (reemplaza
// todas), accuracy_m, captured_at o node (otro nodo en un sitio de nodo, que pasa a su lote).
// El tipo y el lote no cambian: se borra y se marca de nuevo.
// 404 sin la finca, el elemento o el nodo; 409 si el nodo ya tiene sitio; 422 si la figura
// nueva no es válida para su tipo
// DELETE /farms/{farm_id}/features/{feature_id} → 204; 404 sin la finca o el elemento
```

`warnings` señala lo que parece un error de captura y no impide guardar: algo que se sale del
lindero o de su lote, o un lote que pisa a otro, por más de 5 m (el margen del GPS de un
celular). `properties` acepta hasta 20 notas cortas; `spacing_m`, `diameter_mm` y `flow_lph`
tienen rango.

## Clima

### `GET /weather/today?farm_id=finca-uts`

`farm_id` es opcional si el usuario ve una sola finca.

```json
{
  "farm_id": "finca-uts",
  "date": "2026-10-07",
  "precipitation_mm": 4.2,
  "precipitation_probability_pct": 65,
  "source": "open-meteo",
  "fetched_at": "2026-10-07T12:00:00Z"
}
```

Son las dos variables de clima que usa el modelo de riego (`ml/configs/irrigation.yaml`),
calculadas sobre la última consulta a Open-Meteo (`fetched_at`):

- `precipitation_mm`: lluvia de las 24 h anteriores (`etiquetado.md` §6), no la prevista.
- `precipitation_probability_pct`: la mayor probabilidad por hora de las próximas 12 h, del
  pronóstico de esa consulta [PROVISIONAL, `modelo-datos.md` §12].
- Cualquiera de las dos es `null` si el proveedor no la entregó.

El core vuelve a consultar si la última consulta tiene más de 1 h. Si Open-Meteo no
responde, se usa lo guardado y `fetched_at` muestra su antigüedad. `date` es el día en UTC
de `fetched_at`. `404` si la finca no existe, no es del usuario o no tiene ninguna; `400` si
ve varias y no envió `farm_id`; `503` si Open-Meteo no responde y no hay clima guardado.

### `GET /weather/hours?farm_id=finca-uts&from=2026-10-06T12:00:00Z&to=2026-10-07T12:00:00Z`

Lluvia observada hora por hora: el mapa 3D la usa para mostrar si llovía en el instante de
la línea de tiempo (en vivo o reproducido).

```json
{
  "farm_id": "finca-uts",
  "hours": [
    { "hour": "2026-10-07T11:00:00Z", "precipitation_mm": 0.0, "et0_mm": 0.21 },
    { "hour": "2026-10-07T12:00:00Z", "precipitation_mm": 1.4, "et0_mm": 0.08 }
  ]
}
```

- `hour` es el final de la hora que resume (como la entrega Open-Meteo).
- Solo horas observadas, no el pronóstico. Una hora que no se guardó no aparece.
- No consulta al proveedor: devuelve lo que guardaron `/weather/today` y la tarea horaria.
- `from` y `to` son obligatorios y el rango no pasa de 8 días (la consola mira hasta 7).
- `404` y `400` como en `/weather/today`; `400` también si el rango está invertido o es largo.

### `GET /weather/forecast?farm_id=finca-uts`

El pronóstico con el que el riego decide en esta hora, hora por hora. Es el último emitido
hasta la hora en punto, con sus 24 horas desde ella (`forecast_at`); `window` trae las sumas
que recibe el modelo (`forecast_24h_mm` y la probabilidad).

```json
{
  "farm_id": "finca-uts",
  "forecast": {
    "window": {
      "issued_at": "2026-10-07T11:02:00Z",
      "precipitation_mm": 3.4,
      "precipitation_probability_pct": 70.0,
      "hours": 24
    },
    "current": true,
    "hours": [
      { "hour": "2026-10-07T12:00:00Z", "precipitation_mm": 0.0, "precipitation_probability_pct": 10.0, "et0_mm": 0.31 }
    ]
  }
}
```

- `current` es `false` si el pronóstico tiene más de 3 h (`FORECAST_MAX_AGE`): el modelo
  decide entonces sin clima, aunque la respuesta lo siga mostrando.
- `forecast` es `null` si la finca todavía no tiene pronóstico guardado.
- No consulta al proveedor. `404` y `400` como en `/weather/today`.

## Telemetría

### `GET /telemetry/history`

Parámetros: `node_id`, `variable` (`soil_moisture_pct`, `air_temperature_c`,
`air_humidity_pct` o `light_detected`), `from`, `to` (ISO 8601) y `farm_id` opcional. Otra
variable, también `soil_ph`, responde `422`: el histórico todavía no lee las lecturas
manuales (`/telemetry/manual-readings` ya las guarda).

```json
{
  "node_id": "nodo-01",
  "variable": "soil_moisture_pct",
  "unit": "%",
  "interval": "1h",
  "points": [
    { "ts": "2026-10-07T13:00:00Z", "avg": 39.2, "min": 38.1, "max": 40.0 },
    { "ts": "2026-10-07T14:00:00Z", "avg": 38.6, "min": 38.2, "max": 39.1 }
  ],
  "summary": { "avg": 41.2, "min": 30.1, "max": 55.0 }
}
```

El core elige `interval` según el rango (5 min hasta 6 h [PROVISIONAL], 1 h hasta 7 días,
1 d para más) para no superar ~500 puntos. Los intervalos se cuentan en UTC (el de 1 d va de medianoche a medianoche UTC) y
uno sin lecturas no aparece en `points`. `summary` vale `null` en sus tres campos si no hubo
lecturas. `unit` es `%` o `°C`. Para `light_detected` (booleano) `unit` es `fracción`, `avg`
es la fracción de lecturas con luz (0-1) y `min`/`max` valen 0 o 1. `400` si `from > to` o el rango
supera 90 días. Una hora sin zona se toma como UTC.

### `GET /telemetry/recent?node_id=nodo-01&limit=60&after=2026-10-07T14:40:00Z`

Últimas lecturas crudas de un nodo, sin agrupar, para las gráficas en vivo. `limit` va de
1 a 720 (por defecto 60); `after` es opcional y devuelve solo las lecturas posteriores a
esa hora, para que la web pida cada 5 s únicamente lo nuevo y lo una a lo que ya tiene.

```json
{
  "node_id": "nodo-01",
  "interval_s": 5,
  "readings": [
    {
      "seq": 1721,
      "ts": "2026-10-07T14:40:05Z",
      "soil_moisture_pct": 38.5,
      "air_temperature_c": 25.0,
      "air_humidity_pct": 75,
      "light_detected": true
    }
  ]
}
```

Cada lectura tiene los campos de `telemetry.v2` (`seq`, `ts` y las variables), en orden
cronológico. `interval_s` es cada cuánto reporta el nodo: el firmware lee cada 60 s
(`READ_INTERVAL_S`); el simulador usa 5 s para que la maqueta se vea en movimiento. El core
lo calcula como la mediana de la separación entre las lecturas devueltas, y vale `null` con
menos de dos. `400` sin `node_id`; `422` si `limit` está fuera de rango. `farm_id` es
opcional; una hora sin zona en `after` se toma como UTC.

**Nodo de `recent` e `history`:** `node_id` se busca solo en las fincas que ve el usuario.
`404` si no existe o es de una finca ajena, sin distinguir. Como `nodo-01` es único dentro
de una finca y no entre fincas, si el usuario ve dos fincas con ese nodo la ruta responde
`400` y pide `farm_id`. La web compara por `ts`, no por
`seq`, porque `seq` vuelve a cero cuando el nodo se reinicia.

### `GET /telemetry/manual-readings?variable=soil_ph&limit=10`

```json
[
  {
    "id": 12,
    "node_id": "nodo-01",
    "variable": "soil_ph",
    "value": 6.2,
    "measured_at": "2026-10-07T14:15:00Z",
    "notes": "Muestra a 20 cm",
    "created_by": "Ana Pérez"
  }
]
```

### `POST /telemetry/manual-readings`

```json
// Petición
{
  "node_id": "nodo-01",
  "variable": "soil_ph",
  "value": 6.2,
  "measured_at": "2026-10-07T14:15:00Z",
  "notes": "Muestra a 20 cm"
}
```

`201` con el registro creado (mismo formato que la lista) a nombre del usuario de la sesión.
`422` si `value` está fuera de 0–14 (hasta dos decimales), `measured_at` es futura o `notes`
pasa de 200 caracteres. El nodo se busca como en `recent` e `history`: `404` si no existe o es
de una finca ajena, `400` si el identificador se repite en varias fincas y falta `farm_id` (en
la consulta, no en el cuerpo). La finca de la lectura es la del nodo. Unas notas vacías se
guardan como `null`.

En la lista, `variable` es `soil_ph` por defecto; `limit` va de 1 a 100 (10 por defecto); con
`node_id` (y `farm_id` si hace falta) solo las de ese nodo, y sin él las de todas las fincas
que ve el usuario. Van de la tomada más recientemente a la más vieja. `created_by` es el
nombre de quien la anotó, también si después se desactivó su cuenta.

## Riego

### `GET /irrigation/recommendations/latest`

Última recomendación de cada nodo activo de las fincas que ve el usuario, con la misma forma
que un elemento de [`GET /analysis/runs`](#get-analysisrunsnode_idnodo-01limit20). Filtros
opcionales: `farm_id` y `node_id` (este último devuelve una lista de uno, o vacía si el nodo
nunca se analizó). Un nodo o una finca que el usuario no ve responden `404`.

`irrigation_recommended` es la decisión final: la del modelo (`probability ≥` el umbral de
su versión) salvo que la vete una regla dura del core (helada, lluvia ≥ 70 %, datos
inválidos o sin modelo). No hay “confianza” ni duración sugerida.

### `GET /irrigation/nodes/{node_id}`

```json
{
  "node_id": "nodo-01",
  "online": true,
  "valve_open": true,
  "automatic_mode": true,
  "max_duration_s": 3600,
  "active_command": {
    "command_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "origin": "manual",
    "issued_at": "2026-10-07T14:40:00Z",
    "duration_s": 300,
    "ends_at": "2026-10-07T14:45:00Z",
    "status": "accepted",
    "water_volume_l": 12.4
  },
  "water_today_l": 24.5,
  "rain_probability_pct": 82.0,
  "rain_blocks_irrigation": true
}
```

`active_command` es `null` con la válvula cerrada y sin órdenes pendientes. `ends_at` lo
calcula el core: el inicio real (el primer ack `accepted`, o `issued_at` mientras la orden
siga `pending`) más `duration_s`; la web no lo deduce. `valve_open` es la que reporta el
nodo; si su firmware no la reporta, se toma abierta mientras haya un riego aceptado en curso.
`water_today_l` suma los litros desde la medianoche de la finca (Colombia, UTC-5), no la de
UTC. `water_volume_l` son los
litros que lleva el riego en curso, estimados con el caudal nominal o medidos si hay
caudalímetro (ver [Agua aplicada](#agua-aplicada)); `null` si el nodo no tiene caudal
nominal configurado. La web consulta este estado cada 5 s.
`rain_probability_pct` es la mayor probabilidad de lluvia de las próximas 24 h del pronóstico
vigente a la hora de decisión, la misma que usa el veto de la recomendación; `null` sin
pronóstico. `rain_blocks_irrigation` dice si esa probabilidad veta el riego automático
(≥ 70 %, DEC-004): la web lo avisa al confirmar un riego manual, pero no lo impide.

### `POST /irrigation/nodes/{node_id}/commands`

```json
// Encender
{ "action": "start", "duration_s": 300 }
// Apagar
{ "action": "stop" }
```

`202` con la orden registrada (formato de `irrigation-command.v1` más `status:
"pending"`). La API solo la registra en el core; el ingestor la publica en
`avonitor/v1/{farm}/{node}/cmd/irrigation` y el estado cambia a `accepted`, `rejected` o
`completed` cuando llega el ack del nodo, o queda vencida si no llega a tiempo
([ADR 0008](../arquitectura/decisiones/0008-ingestor-pasarela-mqtt.md)). `409` si el
nodo está desconectado o si se pide `start` con la válvula ya abierta; `422` si falta
`duration_s`, si está fuera de 60–3600 s (1 a 60 min, DEC-003) o si supera
`max_duration_s` del nodo. El contrato MQTT admite desde 1 s porque el nodo es la última
barrera; la API y el core son más estrictos. Una orden `stop` queda `completed` cuando el nodo
confirma el cierre.

> `pending` es un estado interno del core (orden registrada, sin ack). No se agrega al
> contrato MQTT, que solo define los estados que reporta el nodo.

### `PATCH /irrigation/nodes/{node_id}/settings`

```json
// Petición (solo los campos que cambian) y respuesta 200 (todos)
{ "automatic_mode": false }
{
  "automatic_mode": false,
  "max_duration_s": 3600,
  "soil_moisture_trigger_pct": 45.0,
  "read_interval_s": 60,
  "nominal_flow_lpm": 4.5
}
```

`automatic_mode` lo cambia cualquier usuario con acceso a la finca (RF-15). Los demás son
parámetros de RF-20 y solo los cambia un `admin` (`403` a un `farmer`). Fuera de rango
responde `422` con el rango en `detail`: `max_duration_s` de 60 a 3600,
`soil_moisture_trigger_pct` de 5 a 95, `read_interval_s` de 10 a 3600 y
`nominal_flow_lpm` mayor que 0 y hasta 200, o `null` para no estimar litros. Son
parámetros, no secretos: las credenciales del nodo y del broker nunca pasan por aquí.

### `GET /irrigation/commands?node_id=nodo-01&limit=20`

```json
[
  {
    "command_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "node_id": "nodo-01",
    "action": "start",
    "duration_s": 300,
    "origin": "manual",
    "issued_at": "2026-10-07T14:40:00Z",
    "status": "completed",
    "detail": null,
    "requested_by": "Ana Pérez",
    "finished_at": "2026-10-07T14:45:00Z",
    "end_reason": "completed",
    "water_volume_l": 22.5,
    "water_volume_source": "estimated"
  }
]
```

`origin`, `action`, `status` y `detail` usan los valores de `irrigation-command.v1`.
`requested_by` es `null` en riegos automáticos. `finished_at` y `end_reason` (RF-17) son
`null` mientras el riego sigue; los motivos de fin están en el
[modelo de datos](../arquitectura/modelo-datos.md#irrigation_commands).

### Riego a mano: `GET` y `POST /irrigation/hand-waterings`, `DELETE /irrigation/hand-waterings/{id}`

Un riego con manguera o regadera cerca de un nodo, sin la válvula del sistema. No es un riego
«manual» (`origin = 'manual'`), que es la orden que la app envía a la válvula. Se anota para
que cuente como riego en la serie horaria del nodo: así el detector de calidad no toma la
subida del suelo por una falla de la sonda y el modelo sabe que hubo agua.

```json
// Petición (POST)
{
  "node_id": "nodo-01",
  "watered_at": "2026-11-25T12:30:00Z",
  "duration_min": 15,
  "water_l": 40,
  "notes": "Con manguera"
}
// Respuesta (201, y cada elemento de la lista)
{
  "id": 3,
  "node_id": "nodo-01",
  "watered_at": "2026-11-25T12:30:00Z",
  "duration_min": 15,
  "water_l": 40.0,
  "notes": "Con manguera",
  "created_by": "Luis",
  "is_mine": true
}
```

`duration_min` (1–240), `water_l` (más de 0 y hasta 1000, un decimal) y `notes` (≤ 200) son
opcionales. `422` si `watered_at` es futura o un valor sale de su rango. El nodo se busca como
en `/telemetry/manual-readings` (`404` si es ajeno, `400` si se repite y falta `farm_id` en la
consulta); el autor es el usuario de la sesión. `is_mine` dice si lo anotó él.

En la lista, del más reciente al más viejo: con `node_id` (y `farm_id` si hace falta) solo los
de ese nodo, sin él los de todas las fincas que ve el usuario; `from` y `to` (opcionales,
incluidos) filtran por `watered_at` (`400` si están invertidos); `limit` de 1 a 100 (20 por
defecto). `DELETE` responde `204`; lo puede hacer quien lo anotó o un `admin` (`403` a otro
miembro de la finca, `404` si no existe o es de una finca ajena).

## Alertas

### `GET /alerts?status=new,seen`

`status` acepta una lista separada por comas; sin él devuelve todas (`422` con un estado que
no existe). `farm_id` la limita a una finca (`404` si el usuario no la ve). Solo devuelve las
alertas de las fincas que ve el usuario, ordenadas por estado (nuevas primero), severidad (más
grave primero) y fecha.

```json
[
  {
    "id": "5b0c2f4e-8d1a-4f39-9a57-2c1e7d6b3f10",
    "farm_id": "finca-uts",
    "node_id": "nodo-02",
    "kind": "node_offline",
    "severity": "critical",
    "title": "nodo-02 desconectado",
    "description": "Sin conexión desde el 07/10 07:02. Revise la alimentación y el Wi-Fi del nodo.",
    "status": "new",
    "created_at": "2026-10-07T12:17:00Z",
    "updated_at": "2026-10-07T12:17:00Z",
    "resolved_at": null,
    "displayed_at": "2026-10-07T12:17:04Z",
    "check_key": null,
    "model_version": null,
    "evidence": null,
    "feedback": null,
    "feedback_at": null
  }
]
```

`kind` dice qué la generó: `node_offline` (el nodo publicó su Last Will y sigue desconectado
3 min después, o lleva más de 10 min sin mandar datos, RF-21; el título dice «se desconectó» o
«no está mandando datos»; se cierra sola, con una nota, cuando el nodo vuelve a mandar datos),
`irrigation_failed` (un riego venció sin respuesta, el nodo lo rechazó o se cortó por
seguridad), `threshold` (la última lectura del nodo cruzó una regla de `alert_rules`, RF-12;
el título es el nombre de la regla y el nodo) o `anomaly` (el detector `quality` encontró una
lectura dudosa en la última revisión del nodo, ADR 0013). Las genera el core desde el ingestor:
las de umbral al guardar cada lectura y las demás en una revisión cada 60 s.

Una alerta `anomaly` trae qué revisión la disparó (`check_key`: `soil_stuck`,
`soil_disconnected`, `soil_saturated`, `soil_jump`, `light_never`, `light_at_night` o
`air_sensor_missing`), la versión del detector (`model_version`), los números en que se basa
(`evidence`, por ejemplo `{"hours": 8, "soil_moisture_pct": 43.2}`) y la respuesta a «¿Fue
correcta?» (`feedback`, `feedback_at`; ver `POST /alerts/{alert_id}/feedback`). En el piloto
solo avisan: la descripción termina en «a revisar». Salen una vez por episodio, como las de
umbral. En las demás alertas esos cinco campos son `null`.

Una alerta `threshold` sale una vez por episodio: la misma regla vuelve a avisar en ese nodo
solo después de una lectura normal, así que resolverla con la variable todavía fuera del
umbral no la repite. Solo cuentan lecturas de los últimos 10 min. Si un nodo tiene una regla
propia para la misma variable y el mismo operador, reemplaza a la de la finca.

| Campo | Valores |
|---|---|
| `severity` | `info`, `warning`, `critical` |
| `status` | `new` (nueva), `seen` (vista), `resolved` (resuelta) |
| `displayed_at` | Primera vez que una web la mostró (`null` si nadie la ha visto); ver `POST /alerts/displayed` |

### `POST /alerts/displayed`

```json
// Petición: de 1 a 200 identificadores
{ "alert_ids": ["5b0c2f4e-8d1a-4f39-9a57-2c1e7d6b3f10"] }
```

`204`. La web avisa las alertas nuevas que acaba de mostrar y la API guarda en `displayed_at`
la hora del servidor de la primera vez, para medir la latencia de V5 (RNF-04, ≤ 10 s) como
`displayed_at − created_at` (P-10, [PROVISIONAL]). `created_at` queda a lo sumo 3 s después de
la lectura, por el ciclo del ingestor. Ignora sin error las alertas de fincas que el usuario no
ve, las que no existen y las ya mostradas. La medición solo vale con la web abierta: una alerta
que llega sin nadie mirando se muestra cuando alguien entra.

### `PATCH /alerts/{alert_id}`

```json
// Petición
{ "status": "seen" }
```

`200` con la alerta actualizada. Solo se permite avanzar `new → seen → resolved` o
`new → resolved`; `409` en otro caso. `404` si la alerta no existe o es de una finca que el
usuario no ve. La pueden cambiar el `admin` y el `farmer` de la finca.

### `POST /alerts/{alert_id}/feedback`

```json
// Petición
{ "correct": false }
```

`200` con la alerta y su `feedback`. Responde si la alerta del detector fue correcta: es la
etiqueta real con que se mide `quality` en el piloto (ADR 0013). La pueden responder el
`admin` y el `farmer` de la finca, y una respuesta nueva reemplaza a la anterior; el core guarda
también quién respondió. `404` si la alerta no existe o es de una finca que el usuario no ve;
`409` si no es una alerta `anomaly`.

### `GET /alerts/rules?farm_id=finca-uts`

Reglas con umbral (RF-12) de las fincas que ve el usuario, activas o no, por finca y nombre.
`farm_id` es opcional; `404` si pide una finca que no ve. `node_id` es `null` si la regla vale
para toda la finca. `editable` dice si quien pregunta puede ajustarla, para que la web no
repita el permiso.

```json
[
  {
    "id": "2b0e…",
    "farm_id": "finca-uts",
    "node_id": null,
    "name": "Suelo seco",
    "metric_key": "soil_moisture_pct",
    "operator": "<=",
    "threshold_value": 45.0,
    "severity": "warning",
    "is_active": true,
    "editable": false
  }
]
```

### `PATCH /alerts/rules/{rule_id}`

```json
// Petición: uno o más de estos campos
{ "threshold_value": 40, "severity": "critical", "is_active": true }
```

`200` con la regla actualizada; vale para las alertas que se generen desde ahora. La variable y
el operador no cambian (otra condición es otra regla). `400` si el umbral sale del rango de la
variable (humedades de 0 a 100 %, temperatura de −20 a 60 °C, como `telemetry.v2`); `422` si
la petición no cambia nada o trae otro campo; `404` si la regla no existe o es de una finca
que el usuario no ve. **[PROVISIONAL] (P-36):** la ajusta solo el `admin` (`403` al `farmer`),
salvo que `API_ALERT_RULES_FARMERS_CAN_EDIT=true` deje al `farmer` en sus fincas.

---

## Agua aplicada

Propuesta de campos para mostrar el consumo de agua de cada riego (RF-14). El caudalímetro
es opcional: sin él, el core estima los litros con el tiempo de bomba encendida × el caudal
nominal del nodo (`nominal_flow_lpm`); sin caudal nominal, los litros quedan en `null`. El
simulador llena valores de ejemplo. `water_volume_source` dice de dónde salen (`measured`,
`estimated` o `simulated`) y la web marca los que no son medidos.

| Dónde | Campo | Unidad |
|---|---|---|
| `GET /irrigation/commands` | `water_volume_l`: litros de ese riego (`null` si sigue en curso o no se pueden estimar) y `water_volume_source` | L |
| `GET /irrigation/nodes/{node_id}` | `water_today_l`: litros aplicados hoy en el nodo | L |
| `GET /irrigation/nodes/{node_id}` | `active_command.water_volume_l`: litros que lleva el riego en curso | L |

## Bombas y agua de la fuente

Riego se organiza por bomba (dominio `water`). Cada bomba saca el agua de un pozo (`well`), un
tanque (`tank`) o la red (`network`) y riega unos nodos; un nodo tiene a lo sumo una bomba.
Los litros salen de las órdenes de riego de sus nodos (sección anterior). Una bomba de una
finca que el usuario no ve responde 404, como una que no existe.

### `GET /water/pumps?farm_id=finca-uts`

```json
[
  {
    "id": "8b0c…",
    "farm_id": "finca-uts",
    "name": "Pozo del lote 1",
    "source_kind": "well",
    "source_capacity_l": 10000,
    "max_flow_lpm": 40,
    "node_ids": ["nodo-01", "nodo-02"],
    "level": {
      "measured_l": 8000,
      "measured_at": "2026-11-21T12:00:00Z",
      "used_since_l": 600,
      "available_l": 7400,
      "available_pct": 74.0
    },
    "water_today_l": 30,
    "water_total_l": 1250
  }
]
```

- `level` es `null` si nunca se midió la fuente (y siempre en la red). `available_l` es la
  medición menos lo regado desde entonces, sin bajar de cero: no cuenta la recarga del pozo
  [PROVISIONAL hasta el caudalímetro o un sensor de nivel]. `available_pct` es `null` sin
  capacidad.
- `water_today_l` cuenta desde la medianoche de la finca (UTC−5); `water_total_l`, desde el
  alta de la bomba.

### `POST /water/pumps?farm_id=finca-uts` y `PATCH /water/pumps/{pump_id}` (solo `admin`)

Cuerpo: `name`, `source_kind` (solo al crear), `source_capacity_l`, `max_flow_lpm` y `node_ids`
(identificadores públicos; reemplaza la lista). Responde la bomba como en el `GET`. 403 a un
`farmer`; 409 si ya hay una bomba con ese nombre en la finca; 422 si un nodo no es de la
finca o si una bomba de la red lleva capacidad.

### `POST /water/pumps/{pump_id}/levels`

Una medición a mano del agua de la fuente (varilla del pozo o regla del tanque), como el pH:
la puede registrar quien ve la finca. Cuerpo: `{"level_l": 8000, "measured_at": "…"}`.
Responde la bomba. 422 en la red, si pasa la capacidad o si es de una hora futura.

### `GET /water/pumps/{pump_id}/history?days=7`

Litros por día de la finca, del más viejo a hoy (`days` de 1 a 62, 7 por defecto):

```json
{ "pump_id": "8b0c…", "days": [{ "day": "2026-11-21", "water_l": 20.0 }, { "day": "2026-11-22", "water_l": 30.0 }], "total_l": 50.0 }
```

---

## Análisis del modelo

Cada ejecución del modelo de riego guarda sus entradas y su resultado, para poder ver las
predicciones (clasificación) y las recomendaciones que generaron.

### `GET /analysis/runs?node_id=nodo-01&limit=20`

```json
[
  {
    "id": "0b6f1c9e-5d3a-4c1e-9a77-2f0f3c8d1e42",
    "node_id": "nodo-01",
    "farm_id": "finca-uts",
    "created_at": "2026-10-07T14:28:00Z",
    "irrigation_recommended": false,
    "probability": 0.83,
    "reason": "No se riega: probabilidad de lluvia de 80 % en las próximas 24 h (bloquea desde 70 %). El modelo recomendaba regar (probabilidad 0,83, umbral 0,21).",
    "model_version": "irrigation-0.2.0",
    "trigger": "automatic",
    "inputs": {
      "soil_moisture_pct": 37.9,
      "air_temperature_c": 24.1,
      "air_humidity_pct": 71.0,
      "light_detected": 1,
      "precipitation_mm": 4.2,
      "precipitation_probability_pct": 80
    }
  }
]
```

De la más reciente a la más vieja, solo de los nodos que ve el usuario (`node_id` y `farm_id`
opcionales; `limit` de 1 a 100, 20 por defecto). `id` es un UUID.

- `inputs` son las seis variables del FDC (`ml/configs/irrigation.yaml`) de la hora de
  decisión; `null` si faltó el dato. `precipitation_mm` es la lluvia de las **24 h
  anteriores**, no la prevista; la prevista se resume en `precipitation_probability_pct`
  (máximo de las próximas 24 h). El vector completo que vio el modelo (38 features) queda
  en el core para auditar y reentrenar.
- `light_detected` es la fracción de lecturas con luz en la última hora (0-1).
- `probability` y `model_version` son `null` si no se pudo consultar el modelo (inferencia
  caída o sin modelo vigente): entonces `irrigation_recommended` es `false` y `reason` dice
  por qué.
- `reason` es una explicación corta en español que arma el core; empieza por la regla que
  mandó.
- `trigger` es `automatic` (programado) o `manual` (`POST /analysis/runs`).

### `POST /analysis/runs`

Ejecuta el modelo ya para los nodos en línea de las fincas que ve el usuario (`farm_id`
opcional) y devuelve `201` con las ejecuciones nuevas, con la forma de `GET /analysis/runs` y
`trigger=manual`. `409` si no hay nodos en línea. Un nodo cuyo análisis falla queda en el log
del servidor y no aparece en la respuesta. No riega: solo guarda la recomendación.

El análisis programado lo corre `avonitor-recommend` cada 30 min (`infra/README.md`). Ese sí
riega solo los nodos en modo automático (CU-08) si se cumple todo esto:

- el modelo consultado recomienda regar (sin modelo o sin inferencia no se riega);
- la humedad del suelo del análisis está por debajo de `soil_moisture_trigger_pct` del nodo;
- el nodo mandó datos hace 10 min o menos, está en línea y no está regando.

La orden sale con `origin=automatic`, `recommendation_id` y `duration_s` = 10 min
[PROVISIONAL], nunca más que `max_duration_s`. La lluvia ≥ 70 % ya la descuenta la
recomendación (DEC-004).

### `GET /analysis/model`

```json
{
  "model_version": "irrigation-0.2.0",
  "algorithm": "gradient_boosting/temporal",
  "trained_at": "2026-11-21T16:50:39Z",
  "features": ["soil_moisture_pct", "air_temperature_c", "..."],
  "metrics": { "accuracy": 0.8771, "f1": 0.5423 },
  "targets": { "accuracy": 0.8, "f1": 0.8 },
  "schedule_minutes": 30,
  "next_run_at": "2026-10-07T15:00:00Z"
}
```

`metrics` las publica `ml/` al registrar el modelo (`test_metrics` de `metadata.json`, con
`avonitor-register-model`); `{}` si no trae. El ejemplo es `irrigation-0.2.0`, entrenado solo
con datos simulados: su F1 de prueba (0,54) no llega a la meta. `targets` son las metas de validación del
proyecto: exactitud ≥ 0,80 (RNF-01) y F1 ≥ 0,80 (RNF-02). `next_run_at` es la próxima
ejecución programada: 30 min (`schedule_minutes`) después del último análisis
`trigger=automatic`. La calcula el core y la web solo muestra la cuenta regresiva. Es `null`
si el análisis programado nunca corrió o ya debió correr y no lo hizo.

El modelo es el mismo para todas las fincas: cualquier usuario con sesión ve la ficha. `404`
si no hay un modelo vigente.

## Reportes

### `GET /reports`

Lista de reportes generados, el más reciente primero: `id`, `title`, `from`, `to`,
`node_ids`, `created_at`, `created_by`, `status` (`ready` o `generating`).

`id` es un UUID y `created_by` el nombre de quien lo pidió. Un usuario ve un reporte solo si
ve todos sus nodos: un `farmer` no ve uno que incluya un nodo de una finca ajena, aunque lo
haya pedido un `admin`.

### `POST /reports`

```json
{ "title": "Semana 41", "from": "2026-09-30T00:00:00Z", "to": "2026-10-07T23:59:59Z", "node_ids": ["nodo-01"] }
```

`201` con el reporte y su resumen (la forma de `GET /reports/{report_id}`), ya `ready`: el
core lo arma en la misma petición. `422` si `from >= to`, el rango pasa de 90 días, no hay
nodos o `title` está vacío o pasa de 150 caracteres. Cada nodo se busca como en
`/telemetry/recent`: `404` si no existe o es de una finca ajena, `400` si se repite en varias
fincas y falta `farm_id` (en la consulta).

### `GET /reports/{report_id}`

El reporte con su resumen, calculado por el core:

```json
{
  "id": "r-0013",
  "title": "Semana 41",
  "from": "...",
  "to": "...",
  "summary": {
    "nodes": [
      {
        "node_id": "nodo-01",
        "name": "Nodo 01",
        "variables": { "soil_moisture_pct": { "avg": 39.9, "min": 30.8, "max": 49.2 } }
      }
    ],
    "irrigation": { "count": 6, "completed": 5, "water_l": 310 },
    "analysis": { "runs": 336, "recommended": 41 },
    "alerts": 3
  }
}
```

Trae además `node_ids`, `created_at`, `created_by` y `status`, como la lista. `404` si no
existe o si incluye un nodo que el usuario no ve. `variables` trae las cuatro de
`telemetry.v2` (`soil_moisture_pct`, `air_temperature_c`, `air_humidity_pct` y
`light_detected`, esta como fracción con luz, igual que el histórico), con los tres campos en
`null` si no hubo lecturas. `irrigation` cuenta las órdenes `start` del periodo, las que
terminaron completas (`end_reason=completed`) y sus litros; `analysis`, los análisis y cuántos
recomendaron regar; `alerts`, las alertas de esos nodos. El resumen se guarda al generar el
reporte y no cambia aunque después lleguen datos del periodo.

### `GET /reports/{report_id}/csv`

El resumen del reporte en CSV (RF-10), como archivo
`avonitor-reporte-<título>-<desde>-<hasta>.csv`. Es una tabla larga: una fila por variable de
cada nodo con `avg`, `min` y `max`, y al final los totales del periodo en `value`
(`irrigation_count`, `irrigation_completed`, `water_l`, `analysis_runs`,
`analysis_recommended` y `alerts`).

```csv
metric,node_id,node_name,avg,min,max,value
soil_moisture_pct,nodo-01,Nodo 01,39.9,30.8,49.2,
air_temperature_c,nodo-01,Nodo 01,,,,
irrigation_count,,,,,,6
alerts,,,,,,3
```

Una variable sin lecturas queda vacía, nunca en `0`. Un texto que empieza por `=`, `+`, `-`,
`@`, un tabulador o un retorno de carro (como un nombre de nodo) va con un apóstrofo delante,
para que la hoja de cálculo no lo ejecute como fórmula; los números no cambian. `404` igual
que `GET /reports/{report_id}` y `409` si el reporte todavía se está generando. La descarga en PDF queda pendiente: necesita
una biblioteca nueva.

## Datasets

### `GET /datasets/irrigation?node_id=nodo-01&from=2026-11-01T00:00:00Z&to=2026-11-30T23:00:00Z`

Descarga en CSV (RF-22) del dataset horario de un nodo, para reentrenar el modelo con datos
reales. Responde `text/csv` con `Content-Disposition: attachment` y el nombre
`avonitor-<finca>-<nodo>-<desde>-<hasta>.csv`.

Una fila por hora en punto UTC de `from` a `to`, las dos incluidas, armada con el mismo
criterio que la serie que el core envía a la inferencia:

```csv
farm_id,node_id,hour,readings,soil_moisture_pct,air_temperature_c,air_humidity_pct,light_detected,precipitation_mm,et0_mm,forecast_precipitation_24h_mm,precipitation_probability_pct,weather_missing,irrigated,irrigated_s
finca-uts,nodo-01,2026-11-18T13:00:00Z,60,39.4,21.3,78.2,1.0,0.0,0.21,4.2,55.0,0,1,600
finca-uts,nodo-01,2026-11-18T14:00:00Z,0,,,,,0.4,0.18,,,1,0,0
```

- **Sensores:** promedio de las lecturas en `(h − 1 h, h]`, sin redondear; `light_detected`
  es la fracción de lecturas con luz y `readings`, cuántas llegaron.
- **Clima:** `precipitation_mm` y `et0_mm` son lo observado en la hora. El pronóstico
  (`forecast_precipitation_24h_mm`, lluvia de las 24 h desde `h`, y
  `precipitation_probability_pct`, su máximo) es el último emitido hasta `h` con 3 h o menos;
  si no hay, las dos columnas van vacías y `weather_missing` en `1`.
- **Riego:** `irrigated` (`1`/`0`) y `irrigated_s`, lo regado en `[h, h + 1 h)`, por la
  válvula o a mano. Un riego a mano sin duración marca la hora (`irrigated` = `1`) sin sumar
  segundos.
- Un dato que no llegó queda **vacío, nunca en `0`**. No hay etiqueta: `ml/` calcula las
  variables de ventana de `ml/configs/irrigation.yaml` a partir de estas columnas.

`400` si `from` o `to` no son horas en punto, están invertidas o abarcan más de 31 días, o si
falta `node_id`. Cada nodo se busca como en `/telemetry/recent`: `404` si no existe o es de una
finca ajena. Lo puede descargar cualquier usuario que vea el nodo.

## Sistema (solo `admin`; sensores y servicio climático, también `technician`)

### Usuarios

- `GET /users`: `id`, `name`, `email`, `role`, `status` (`active` o `invited`),
  `last_login_at` y `farm_ids` (fincas asignadas, por `mqtt_farm_id`), ordenados por nombre.
  Un usuario desactivado no aparece. Un `admin` ve todas las fincas sin asignación, así que su
  `farm_ids` suele venir vacío.
- `POST /users` con `{ "name", "email", "role", "password", "farm_ids" }`: `201` con el
  usuario como `invited`. `password` es una contraseña temporal (8 a 128 caracteres) que el
  administrador le entrega a la persona en persona; no hay correo de invitación. La persona la cambia en su
  primer inicio de sesión (P-27, `modelo-datos.md` §12). `409` si el correo existe, aunque
  sea de un usuario desactivado; el `422` no devuelve la contraseña. `farm_ids` (P-29): un
  `farmer` necesita al menos una finca y un `admin` ninguna (`422` si no se cumple; los
  repetidos se ignoran); `400` si una no existe. En los errores no se crea nada.
- `PUT /users/{user_id}/farms` con `{ "farm_ids" }`: `200` con el usuario y sus fincas
  nuevas, que reemplazan a las anteriores. Las que no vengan dejan de verse en la siguiente
  consulta del agricultor. `422` si la lista está vacía; `400` si una finca no existe; `404`
  si el usuario no existe o está desactivado; `409` si es `admin`, que ya ve todas. En los
  errores no cambia nada.
- `PATCH /users/{user_id}` con cualquiera de `{ "name", "email", "role", "farm_ids" }`:
  `200` con el usuario y sus fincas; lo que no venga no cambia y la contraseña no se edita
  aquí (`422`).
  - Al pasar a `admin` pierde las fincas asignadas.
  - Al pasar a `farmer` necesita `farm_ids` (`400` sin ellas).
  - `422` si no viene nada que cambiar.
  - `400` si una finca no existe.
  - `404` si el usuario no existe o está desactivado.
  - `409` si el correo es de otro usuario, si se le quita el rol al único `admin` activo o si
    queda `admin` con fincas.
  - En los errores no cambia nada.
- `DELETE /users/{user_id}`: `204`. Si el usuario tiene historial (riegos, reportes o
  lecturas manuales a su nombre) no se borra: se desactiva, deja de poder entrar y sale de la
  lista. En los dos casos pierde el acceso a sus fincas y su sesión deja de servir. `404` si
  no existe o ya estaba desactivado; `409` si es el único `admin` activo.

### `GET /system/sensors`

Salud de cada nodo y de cada sensor:

```json
[
  {
    "node_id": "nodo-01",
    "name": "Nodo 01",
    "online": true,
    "last_seen_at": "...",
    "readings_last_hour": 12,
    "expected_readings_per_hour": 12,
    "packet_loss_pct": 2.1,
    "rssi_dbm": -65,
    "sensors": [
      { "key": "dht22", "label": "Temperatura y humedad", "model": "DHT22", "value": 24.1, "unit": "°C", "status": "ok" }
    ],
    "actuators": [{ "key": "relay", "label": "Relé de la válvula", "status": "ok" }]
  }
]
```

`status`: `ok`, `no_data` (el nodo responde pero el sensor no), `offline` o `planned`
(previsto, aún no instalado). `packet_loss_pct` sale de los huecos en `seq` de
`telemetry.v2`; la meta del proyecto es una pérdida de datos de máximo 5 %. `rssi_dbm` es
la última señal Wi-Fi que reportó el nodo (`node-status.v1`).

Cómo lo calcula hoy el core (`domains/devices/hardware.py`):

- Un elemento por nodo activo de todas las fincas. `403` a un `farmer`; un `technician` lo ve.
- Todos los nodos llevan el equipo del firmware: `soil` (YL-100, `%`), `dht22` (DHT22, con la
  temperatura en `°C` como `value`) y `ldr` (LDR, `value` y `unit` en `null`: solo dice si hay
  luz), y el actuador `relay` (relé de la bomba). Las tablas `sensors` y `sensor_status` todavía
  no se usan, así que ningún elemento sale `planned`.
- Un sensor está `offline` si el nodo está desconectado; `no_data` si el nodo está en línea
  pero su última lectura tiene más de 5 min o no trae la variable del sensor; si no, `ok`. El
  relé está `ok` u `offline` según la conexión del nodo. `value` es el último valor, también
  con el nodo desconectado.
- `readings_last_hour` cuenta las lecturas medidas en la última hora; `packet_loss_pct` es la
  pérdida de esa hora (`null` sin lecturas con `seq`). `expected_readings_per_hour` es 60,
  porque el firmware lee cada 60 s.

### Kit de cada nodo

`GET /system/kit-catalog` lista los componentes que puede llevar un nodo, con sus
especificaciones (`domains/devices/kit.py`):

```json
[{"model": "YL-100", "label": "Humedad del suelo", "sensor_type": "soil_moisture",
  "unit": "%", "max_per_node": 2,
  "specs": [{"label": "Pin", "value": "GPIO 34"}, {"label": "Rango", "value": "0–100 % …"}]}]
```

`GET /system/kits` (con `farm_id` opcional) devuelve el kit de cada nodo activo, y
`PUT /system/kits/{node_id}` (con `farm_id` si el nodo se repite en varias fincas) lo
reemplaza:

```json
{"items": [{"model": "YL-100", "count": 2}, {"model": "DHT22", "count": 1}]}
```

```json
{"node_id": "nodo-01", "farm_id": "finca-uts", "name": "Nodo 01", "defined": true,
 "items": [{"model": "YL-100", "count": 2}, {"model": "DHT22", "count": 1}],
 "sensors": [{"key": "soil_1", "model": "YL-100", "label": "Humedad del suelo", "unit": "%"},
             {"key": "soil_2", "model": "YL-100", "label": "Humedad del suelo", "unit": "%"},
             {"key": "air", "model": "DHT22", "label": "Temperatura y humedad del aire",
              "unit": "°C · % HR"}]}
```

- `defined` es `false` mientras el nodo usa el kit de fábrica del firmware. `sensors` va en
  el orden del catálogo.
- `422` si un modelo no está en el catálogo, se repite o pide más unidades que
  `max_per_node` (hasta 2 YL-100 [PROVISIONAL]).
- El kit documenta el hardware: cambiarlo no reconfigura el nodo.

### Servicio climático

- `GET /system/weather-service`: `provider`, `status` (`ok` o `error`, el de la última
  consulta), `last_success_at`, `success_rate_24h_pct` y `checks` (las 10 últimas consultas,
  de la más reciente a la más antigua, con `at`, `status`, `latency_ms` y `detail`, que solo
  viene si falló). Cuentan todas las consultas: las de `GET /weather/today` y las de prueba.
  Sin consultas, `status` y `success_rate_24h_pct` son `null`.
- `POST /system/weather-service/check`: hace una consulta de prueba (coordenadas de
  Bucaramanga, sin guardar clima) y devuelve el estado. `502` con el motivo si el proveedor
  falla; la consulta queda registrada igual.
