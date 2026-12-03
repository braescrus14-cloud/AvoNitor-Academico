# Despliegue en los servidores del CIAI

AvoNitor se publicará en los servidores del CIAI, con el mismo estándar que todos los
proyectos del centro (también el CIAI Hub). Una solicitud que no lo cumple se devuelve, así
que cualquier cambio en un `Dockerfile`, en `infra/` o en la forma de arrancar un servicio
se revisa contra esta lista.

## Requisitos mínimos

| Requisito | Qué significa aquí |
|---|---|
| Docker con un `Dockerfile` del repositorio | El servidor hace `docker build`, sin pasos a mano ni programas aparte |
| Sin permisos de administrador | Corre con un usuario y grupo **cualquiera** que asigna el servidor (no root, ni el grupo 0); sin modo privilegiado, acceso a Docker, GPU ni carpetas del servidor |
| Escucha en `0.0.0.0` y en el puerto de la ficha | Nunca en `localhost` ni `127.0.0.1` dentro del contenedor |
| Ruta de salud | Responde 200 cuando está lista (p. ej. `/health`); la imagen trae `wget` para que el servidor la consulte, o un `HEALTHCHECK` si no es web |
| Arranca en menos de 90 s | Hasta que la ruta de salud responde; nada de descargar modelos o preparar datos al arrancar |
| Ninguna clave en el repositorio | Todo por variables de entorno; `.env.example` con valores falsos y el `.env` real en el servidor |
| `main` siempre se puede desplegar | Cada cambio en `main` se despliega solo en menos de un minuto; lo que no esté listo va en otra rama |
| Dos copias a la vez | Corre en los dos servidores y cada visita llega a cualquiera: sesiones y datos en la BD o en `/data`, nunca solo en memoria |
| Registros por consola | Avisos y errores a stdout/stderr, no a archivos dentro del contenedor |
| Lo que se guarda va en `/data` | El servidor la conecta al almacenamiento del proyecto y se conserva entre versiones; lo demás se pierde |
| README que explique cómo correrlo | Cualquiera del CIAI lo levanta con Docker siguiendo el README |
| Límites | Hasta 2 CPU y 2 GB de RAM por contenedor, sin GPU salvo que se justifique |

Además:

- Se publica con **Cloudflare Tunnel** (`proyecto.ciaiuts.com`); el puerto nunca se abre a internet.
- Si la versión nueva no responde, el servidor vuelve sola a la anterior.
- Cada petición: máximo **100 MB y 100 s** (Cloudflare). Las subidas grandes van por partes y
  los procesos largos, en segundo plano.
- El **HTTPS lo pone Cloudflare**: la aplicación recibe HTTP y no redirige a HTTPS por su cuenta.

## Estado de cada componente

| Componente | Estado | Qué falta |
|---|---|---|
| Web (`apps/web`) | Cumple | — |
| API (`services/api`) | Cumple | Sin puertos publicados: solo la alcanza nginx. El puerto de la ficha (3400) es el de la web. `HEALTHCHECK` en Python, porque la imagen no trae `wget`; el servidor consulta la salud desde fuera con `curl` |
| Inferencia (`services/inference`) | Cumple | El modelo se monta desde `/mnt/almacenamiento/avonitor/models` en `/data/models`, solo para leer. Arranca en 3 s |
| Ingestor (`services/ingestor`) | Cumple | Uno por nodo, cada uno con su `MQTT_CLIENT_ID`. La base deja pasar un solo mensaje de los dos (ADR 0011). `HEALTHCHECK` con un latido que solo escribe mientras hay broker |
| Tareas programadas | Cumple | Clima y recomendación corren una vez por franja entre los dos nodos (`avonitor_core/scheduling.py`) |
| Broker MQTT | Fuera de los servidores | Es un servicio gestionado con TLS en el 8883 ([ADR 0011](../arquitectura/decisiones/0011-broker-mqtt-gestionado.md)): no se despliega aquí, como la base de datos. Nodos e ingestores se conectan hacia afuera |

La configuración de los servidores del CIAI se gestiona por separado. Para levantar el entorno de desarrollo, consulta la [guía de infraestructura local](../../infra/README.md).

### API: clave de las sesiones

El `.env` del servidor lleva `API_ENV=production` y una `API_SECRET_KEY` propia de al menos
32 caracteres (`python -c "import secrets; print(secrets.token_urlsafe(48))"`), la **misma en
las dos copias**: un token firmado por una debe valer en la otra. Con `production` la API no
arranca sin ella. Con `development` (el valor de `.env.example`) arranca, pero cada copia
firma con su propia clave al azar: las sesiones se caen al reiniciar y al pasar de una copia a
otra.

### Web

`apps/web/Dockerfile` se construye solo y sirve la web con nginx:

```bash
docker build -t avonitor-web apps/web                                   # desde la raíz
docker run --rm -p 8080:8080 --user 12345:12345 -e PORT=8080 avonitor-web   # http://localhost:8080
```

- **Puerto:** `PORT` (8080 por defecto) es el puerto de la ficha; nginx escucha en `0.0.0.0:${PORT}`.
- **Salud:** `GET /health` (o `/healthz`) responde `ok`; el `HEALTHCHECK` la consulta con `wget`.
- **Usuario:** funciona con cualquier uid y gid. El Dockerfile abre `conf.d` y la caché de
  nginx como `/tmp` porque la configuración se escribe al arrancar.
- **Dos copias:** la web no guarda nada en el servidor; la sesión vive en el navegador y los
  datos, en la API.
- **Cloudflare:** a la API se le reenvían el esquema (`X-Forwarded-Proto`) y la IP real
  (`CF-Connecting-IP`) que pone Cloudflare; sin Cloudflare se usan los de la conexión.
- **Con datos simulados** (`--build-arg VITE_USE_MOCKS=true`) la web funciona sola, sin
  API: sirve para la presentación pública. Con la API real, `API_UPSTREAM` apunta a la
  dirección de la API en la red del servidor (en Compose es `api:8000`). El `resolver` de
  `nginx.conf.template` es el DNS interno de Docker: si el servidor usa otra red, se ajusta.
- **Inicio de sesión:** nginx deja 5 intentos por minuto por cliente (`CF-Connecting-IP`) y
  60 por minuto por conexión; el resto recibe 429 con `{"detail": "..."}`. Detrás del túnel
  la conexión es siempre la de cloudflared, así que el segundo límite es común a todos. Cada
  copia de la web cuenta por su lado. La API suma un límite por correo
  (`services/api/src/avonitor_api/login_throttle.py`), también por copia.
- `deploy.test.js` y `security-headers.test.js` comprueban estos puntos en cada `npm test`.
