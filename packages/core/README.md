# Núcleo de negocio (`packages/core`)

Paquete Python **`avonitor_core`** con toda la lógica de negocio: dominios, reglas,
persistencia (SQLAlchemy) y migraciones (Alembic). **No sabe nada de HTTP ni de MQTT**:
la API, el ingestor y las tareas programadas lo importan y llaman a sus servicios.
Por eso cada uno se puede desplegar en un servidor distinto sin duplicar reglas.

```
src/avonitor_core/
├── config.py        # configuración del núcleo (BD, URL de inferencia, clima)
├── db.py            # engine, sesión, Base y TimestampMixin
├── models.py        # registra las tablas de todos los dominios en Base.metadata
├── farm_setup.py    # comando avonitor-farm y altas compartidas con la API
├── scheduling.py    # tareas programadas que corren una sola vez aunque haya dos copias
├── utc.py  numbers.py  # fechas en UTC y números para lo que sale hacia JSON
├── integrations/    # clientes externos: servicio de inferencia, clima
└── domains/         # UN paquete por dominio
    ├── _template/   # plantilla para copiar
    ├── telemetry/  irrigation/  alerts/  devices/  farms/  weather/  auth/  reports/  water/
```

Cada dominio tiene siempre las mismas capas:

| Archivo | Responsabilidad |
|---|---|
| `models.py` | Tablas SQLAlchemy |
| `schemas.py` | Objetos de entrada y salida (Pydantic): lo que cruza la frontera del núcleo |
| `repository.py` | Consultas a la base de datos |
| `service.py` | Casos de uso y reglas de negocio. Es la única puerta de entrada al dominio |

**Reglas:**
- Afuera del núcleo solo se usan `service.py` y `schemas.py`; nunca `models` ni `repository`.
- Un dominio no importa `models` ni `repository` de otro: habla con su `service`.
- Sin `import fastapi` ni `import aiomqtt` aquí dentro.
- Una FK hacia otro dominio se declara por nombre de tabla (`ForeignKey("farms.id")`), sin
  importar sus models. Por eso quien use la base importa antes `avonitor_core.models`.

## Migraciones

Las pruebas del core usan SQLite en memoria (`tests/conftest.py`). La migración se genera
contra un PostgreSQL y se revisa a mano.

```bash
cd packages/core
uv run alembic revision --autogenerate -m "telemetry: tabla de lecturas"
uv run alembic upgrade head
```

### Las tablas no se ven desde la API de Supabase

Supabase publica el esquema `public` en su API REST con la clave pública (roles `anon` y
`authenticated`). AvoNitor no usa esa API: el core entra directo a PostgreSQL como dueño de
las tablas. La migración `security: rls y sin acceso publico` activa RLS sin políticas en
todas las tablas y les quita a esos dos roles todos los permisos, también los que Supabase da
por defecto a las tablas nuevas. El core, como dueño, no queda sujeto a RLS.

Una tabla nueva nace sin permisos para esos roles, pero sin RLS. Su migración la activa:
`op.execute("ALTER TABLE public.<tabla> ENABLE ROW LEVEL SECURITY")`; si lo olvida, la
prueba de abajo falla.

`tests/test_migrations.py` lo comprueba contra un PostgreSQL real, porque RLS no existe en
SQLite. Necesita un servidor donde el usuario pueda crear bases y roles, como el de
`infra/local/start.sh`; sin la variable, la prueba se omite. Nunca la apuntes a Supabase.

```bash
AVONITOR_TEST_POSTGRES_URL=postgresql+psycopg://avonitor:avonitor-local@127.0.0.1:55432/avonitor \
  uv run pytest packages/core/tests/test_migrations.py
```

## Primer administrador

Con las migraciones aplicadas, desde la raíz:

```bash
uv run --package avonitor-core avonitor-create-admin --name "Ana Pérez" --email ana@finca.co
```

La contraseña se pide dos veces y sin eco; nunca va en la línea de comandos. Se guarda como
hash scrypt (`domains/auth/passwords.py`). Los demás usuarios los crea un administrador desde
la API.

## Alta de fincas, lotes y nodos

`avonitor-farm` (`farm_setup.py`) crea la finca con sus reglas de alerta por defecto, sus lotes
(con la variedad que usa el modelo) y sus nodos, y suma una finca a un `farmer` (su alta
desde Sistema › Usuarios ya trae la primera):

```bash
uv run --package avonitor-core avonitor-farm create finca-uts --name "Finca UTS" \
    --municipality "Piedecuesta, Santander" --latitude 7.0811 --longitude -73.0498
uv run --package avonitor-core avonitor-farm add-plot finca-uts "Lote norte" --variety Hass
uv run --package avonitor-core avonitor-farm add-node finca-uts "Lote norte" nodo-01 --name "Nodo 01"
uv run --package avonitor-core avonitor-farm assign luis@finca.co finca-uts
uv run --package avonitor-core avonitor-farm list
```

Vive fuera de `domains/` porque usa farms, devices, alerts, auth y telemetry, y ningún dominio
puede depender de todos ellos (`docs/arquitectura/dominios.md`).

## Agregar un dominio (p. ej. plagas)

1. Copia `domains/_template` como `domains/pests`.
2. Importa sus `models` en `src/avonitor_core/models.py` y genera la migración.
3. Expón sus casos de uso en la API (`services/api/.../routers/pests.py`).
4. Documéntalo en `docs/arquitectura/dominios.md`.
