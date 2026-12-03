# API REST (`services/api`)

Capa HTTP de AvoNitor con **FastAPI**. Solo recibe peticiones, valida, llama a los
servicios de [`avonitor-core`](../../packages/core/README.md) y responde. **Aquí no van
reglas de negocio ni consultas SQL.**

```bash
uv run --package avonitor-api fastapi dev services/api/src/avonitor_api/main.py   # http://localhost:8000/docs
```

```
src/avonitor_api/
├── main.py      # crea la app y registra routers
├── config.py    # CORS, entorno, secretos y duración del token
├── deps.py      # dependencias: sesión de BD, CurrentUser y AdminUser
├── security.py  # firma y lectura de los tokens (JWT HS256, biblioteca estándar)
├── errors.py    # 422 sin el valor enviado
├── openapi.py   # portada, etiquetas y errores de la documentación (Swagger)
├── login_throttle.py  # fallos de inicio de sesión por correo (429)
├── csv_export.py      # formato común de las descargas CSV (datasets y reportes)
└── routers/     # un archivo por dominio (_template.py como ejemplo); hand_waterings.py
                 # (riego a mano) es una parte de irrigation con su propio archivo
```

Fuera de desarrollo (`API_ENV` distinto de `development`, o sin definir: se asume
producción) la API **no arranca** si
`API_SECRET_KEY` falta, es el valor de `.env.example` o tiene menos de 32 caracteres; el
error dice cómo generar una. La clave va solo en el `.env` del servidor, nunca en el
repositorio.

## Documentación (Swagger)

Con la API corriendo: **Swagger UI** en http://localhost:8000/docs (para probar las rutas) y
**ReDoc** en http://localhost:8000/redoc (para leerla). El esquema está en `/openapi.json`.

Para probar una ruta con token: `POST /api/v1/auth/login` con **Try it out**, copiar el
`access_token` y pegarlo en **Authorize** sin la palabra `Bearer`. Swagger lo recuerda al
recargar.

Cada ruta nueva lleva `summary` y sus errores con `responses=errors(...)` de `openapi.py`;
`tests/test_openapi.py` falla si falta alguno. Los datos de cada respuesta siguen en
[`datos-api.md`](../../docs/diseno/datos-api.md). En el despliegue, nginx solo reenvía `/api/*`:
la documentación no queda expuesta desde la web.

## Autenticación y permisos

`POST /api/v1/auth/login` devuelve un token que dura `API_TOKEN_TTL_MIN` minutos (8 h por
defecto, máximo 24 h). Tras 10 fallos con un mismo correo en 15 min responde 429 hasta que
el más viejo sale de la ventana, sin calcular scrypt. Ese conteo vive en la memoria de cada
proceso; el límite por IP lo pone nginx (`apps/web/nginx.conf.template`). Una ruta protegida declara quién puede entrar con una dependencia:

```python
@router.get("/algo")
def algo(user: CurrentUser): ...  # usuario activo; 401 sin token válido, 403 a un invitado


@router.get("/sistema/algo")
def solo_admin(user: AdminUser): ...  # además, 403 a un farmer y a un technician


@router.post("/devices")
def mantener_nodos(user: MaintainerUser): ...  # admin o technician; 403 a un farmer
```

`MaintainerUser` es para lo que mantiene los nodos: alta y edición, código de conexión y prueba
en vivo, kit y salud de sensores, levantamiento de la finca y servicio climático. Qué puede el
técnico es [PROVISIONAL] (`docs/arquitectura/modelo-datos.md` §12); lo demás de Sistema sigue
siendo `AdminUser`.

Un invitado entra con la contraseña temporal que le dio el admin y, hasta cambiarla, solo
puede usar las rutas que piden `SignedInUser` (`/auth/me` y `/auth/password`).

Qué fincas ve un `farmer` lo decide el core (`AuthService.visible_farms` y
`can_access_farm`): un `admin` o un `technician` ve todas y un `farmer` solo las asignadas en
`farm_users`. La
ruta responde 404 si la finca no es suya, para no revelar que existe (`GET /devices?farm_id=`).
En desarrollo, sin `API_SECRET_KEY`, o con una de ejemplo o de menos de 32 caracteres, los
tokens se firman con una clave al azar que cambia en cada arranque (la API lo advierte en el
registro): la clave de `.env.example` nunca firma un token, porque está publicada en el
repositorio.

Despliegue independiente: `docker build -f services/api/Dockerfile -t avonitor-api .` (desde la raíz).
