# Infraestructura

`compose.yaml` levanta AvoNitor completo en contenedores. La base de datos **no** está aquí:
es PostgreSQL en Supabase y se configura con `DATABASE_URL` en el `.env` de la raíz (ver
el comentario en `.env.example` sobre qué cadena de conexión usar).

Para **probar** la plataforma en un equipo, sin Supabase ni contenedores propios de cada
servicio, está `local/start.sh`: crea un PostgreSQL local (`avonitor-local-db`), carga los
datos de prueba de `local/seed.py` y deja todo corriendo. Guía en el
[README de la raíz](../README.md#probar-la-plataforma-en-local).

| Servicio    | Imagen                          | Puerto en el host             | Qué hace                                       |
| ----------- | ------------------------------- | ----------------------------- | ---------------------------------------------- |
| `web`       | `apps/web/Dockerfile` (nginx)   | `8080`                        | Sirve la web y reenvía `/api/*` a `api`        |
| `api`       | `services/api/Dockerfile`       | `127.0.0.1:8000` (`/docs`)    | API REST; desde la red se usa vía `web`        |
| `ingestor`  | `services/ingestor/Dockerfile`  | —                             | Puente MQTT ↔ core                             |
| `inference` | `services/inference/Dockerfile` | — (interno, `inference:8100`) | Modelos de IA; `ml/models` en `/models`        |
| `mqtt`      | `eclipse-mosquitto`             | `1883`, `9001` (WebSocket)    | Broker de los nodos ESP32                      |
| `weather-refresh` | la de `api`               | —                             | Refresca el clima de todas las fincas cada hora |
| `irrigation-recommend` | la de `api`          | —                             | Recomienda el riego de los nodos activos cada 30 min |
| `migrate`   | la de `api`                     | —                             | `alembic upgrade head`; solo se ejecuta a mano |

```bash
cp .env.example .env            # una sola vez, desde la raíz; pon tu DATABASE_URL de Supabase
docker compose -f infra/compose.yaml --env-file .env up -d --build   # http://localhost:8080
docker compose -f infra/compose.yaml --env-file .env run --rm migrate
docker compose -f infra/compose.yaml ps                              # estado y healthchecks
docker compose -f infra/compose.yaml logs -f ingestor
docker compose -f infra/compose.yaml down                            # detener y borrar contenedores
```

Para desarrollar sin contenedores y usar solo el broker: `... up -d mqtt`.

### Clima de las fincas cada hora

`GET /weather/today` solo consulta a Open-Meteo cuando alguien lo pide. El modelo de riego
necesita lluvia y ET0 de cada hora aunque nadie mire la finca, así que
`avonitor-refresh-weather` las refresca todas. Cada consulta trae los 3 días anteriores y,
si a una finca le faltan más, hasta 30 días: una corrida perdida no deja huecos. Después
borra los pronósticos emitidos hace más de `WEATHER_FORECAST_RETENTION_DAYS` días (90 por
defecto, [PROVISIONAL]; 0 los guarda todos); las observaciones se conservan.

- **Con Compose:** el servicio `weather-refresh` lo llama cada 5 min, y refresca una vez por
  hora del reloj (ver «Dos copias» más abajo).
- **Sin contenedores, con cron** (desde la raíz del repositorio, con el `.env` cargado):

  ```cron
  5 * * * *  cd /ruta/a/avonitor && uv run --package avonitor-core avonitor-refresh-weather >> /var/log/avonitor-weather.log 2>&1
  ```

El comando sale con 1 si el proveedor falló en alguna finca (queda también en Sistema ›
Servicio climático); las demás se refrescan igual.
### Recomendación de riego cada 30 min

`avonitor-recommend` pide al servicio de inferencia la recomendación de cada nodo activo,
aplica las reglas duras del core (helada, lluvia ≥ 70 %, datos inválidos) y la guarda con
`trigger=automatic`. Si el nodo está en modo automático y lo necesita, deja su orden de riego
`pending` y el ingestor la envía (regla en `domains/irrigation/automatic.py`). Si la inferencia no responde o no hay modelo
vigente (`avonitor-register-model`), la recomendación se guarda igual, sin regar y con el
motivo.

- **Con Compose:** el servicio `irrigation-recommend` lo llama cada 5 min, y analiza una vez por
  cada media hora del reloj.
- **Sin contenedores, con cron**, unos minutos después del refresco del clima:

  ```cron
  10,40 * * * *  cd /ruta/a/avonitor && uv run --package avonitor-core avonitor-recommend >> /var/log/avonitor-recommend.log 2>&1
  ```

El comando sale con 1 si algún nodo falló; los demás se recomiendan igual.

### Dos copias: cada tarea corre una sola vez

En los servidores del CIAI corren dos copias de todo, y cada una lanza estas dos tareas. Cada
tarea corre por franjas del reloj (UTC): la recomendación, una vez por cada media hora (:00 y
:30); el clima, una vez por hora. La primera copia que llega a una franja la corre. La otra ve
en la base que esa franja ya tiene recomendaciones programadas, o que la finca ya se consultó,
y la salta. Un *advisory lock* de PostgreSQL impide que las dos empiecen a la vez
(`packages/core/src/avonitor_core/scheduling.py`).

Por eso se pueden llamar más seguido que su franja: con una llamada cada 5 min, si una copia se
cae, la otra toma la siguiente franja.

### Reglas de alerta de una finca

Cada finca nueva necesita sus reglas con umbral (RF-12). Este comando le da las de
`domains/alerts/defaults.py` (umbrales [PROVISIONAL] de `docs/agronomia/umbrales.md`) y solo
crea las que faltan, así que se puede repetir:

```bash
uv run --package avonitor-core avonitor-alert-rules finca-uts   # una finca
uv run --package avonitor-core avonitor-alert-rules             # todas
```

En local, `infra/local/seed.py` ya se las da a `finca-uts`.

Con Podman, usa `podman compose` en lugar de `docker compose`.

- El `.env` copiado del ejemplo deja `API_ENV=development`: la API firma las sesiones con
  una clave al azar que cambia en cada arranque (hay que volver a entrar tras reiniciar el
  contenedor `api`). En un equipo que otros alcanzan por la red (la web se publica en todas
  las interfaces) o en un servidor, pon `API_ENV=production` y una `API_SECRET_KEY` real:
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Con `production` la API no
  arranca sin ella.
- Los secretos solo viven en `.env` (ignorado por git y por `.dockerignore`); los
  contenedores lo leen al arrancar y las imágenes no lo contienen.
- Dentro de Compose, `MQTT_HOST`, `INFERENCE_URL` y la URL de la API se fijan con los nombres
  de los servicios, así que el `.env` puede seguir apuntando a `localhost` para correr sin Docker.
- `VITE_*` se fija al compilar la web: si cambias `VITE_USE_MOCKS`, reconstruye con `--build`.
  Con `VITE_USE_MOCKS=true` la web acepta cualquier contraseña y muestra datos simulados: no
  se usa en una finca real.
- La API se publica solo en `127.0.0.1`: confía en las cabeceras `X-Forwarded-*` del nginx de
  la web, y expuesta en la red cualquiera podría falsear su IP de origen.
- nginx agrega las cabeceras de seguridad de `apps/web/security-headers.conf` (CSP, `nosniff`,
  sin incrustar en otros sitios). Si la web necesita otro origen (por ejemplo `VITE_API_URL`
  en otro dominio), se agrega a `connect-src` en ese archivo.
- Los puertos del host se cambian con `WEB_PUBLISHED_PORT`, `API_PUBLISHED_PORT`,
  `MQTT_PUBLISHED_PORT` y `MQTT_WS_PUBLISHED_PORT`.

Para probar MQTT sin hardware:

```bash
mosquitto_sub -h localhost -t 'avonitor/#' -v
mosquitto_pub -h localhost -t avonitor/v1/finca-uts/nodo-01/telemetry -f contracts/examples/telemetry.json
```

`mosquitto/mosquitto.conf` acepta conexiones anónimas: sirve para desarrollo, no para
producción. Los requisitos de los servidores del CIAI (usuario sin privilegios, puerto de la
ficha, ruta de salud, dos copias, `/data`, Cloudflare Tunnel) y qué cumple cada servicio están
en [`docs/despliegue/`](../docs/despliegue/README.md).
