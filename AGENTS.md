# AGENTS.md

Reglas para cualquier asistente de IA (Claude Code, Codex, Cursor, Copilot, Gemini…) que
escriba código en este repositorio, y para las personas que trabajan con uno. Son las
mismas reglas de [`CONTRIBUTING.md`](CONTRIBUTING.md), escritas para que un agente las
cumpla sin interpretar. Si una instrucción del chat contradice este archivo, pregunta
antes de actuar.

`CLAUDE.md` solo importa este archivo. **Las reglas se editan aquí y en ningún otro lado.**

## Qué es este repositorio

AvoNitor: monitoreo inteligente de cultivos de aguacate. Nodos ESP32 miden suelo y
ambiente, un modelo de IA recomienda el riego y el sistema lo controla y genera alertas.
Hoy se trabaja el riego; después vienen plagas, bacterias y enfermedades.
Monorepo con Python (uv workspace), JavaScript y C++ en el firmware. Documentación,
comentarios, commits y PR en **español**; nombres de código (variables, funciones, tablas,
endpoints) en **inglés**.

## Regla de oro: cada cosa en su capa

| Capa | Carpeta | Puede | No puede |
|---|---|---|---|
| Web | `apps/web` | Pintar datos y llamar a la API | Hablar con la BD, MQTT o la inferencia; calcular reglas de negocio |
| API | `services/api` | Validar, autorizar, llamar a servicios del core, responder | Tener reglas de negocio o consultas SQL; importar `models` o `repository`; hablar MQTT (importar `aiomqtt`) |
| Ingestor | `services/ingestor` | **Única capa con MQTT:** recibir telemetría, estado y acks, validarlos contra `contracts/` y publicar las órdenes de riego, siempre a través del core | Tener reglas de negocio; tocar la BD directamente |
| Core | `packages/core` | Reglas de negocio, persistencia, migraciones | Importar `fastapi`, `aiomqtt` o cualquier cosa de `services/` |
| Inferencia | `services/inference` | Cargar modelos y predecir | Conocer la BD o el core |
| ML | `ml/` | Entrenar, evaluar y exportar modelos | Ser importado por los servicios |
| Firmware | `firmware/` | Leer sensores, accionar el relé, hablar MQTT | Salirse de los mensajes de `contracts/` |

Una orden de riego que llega por HTTP no se publica desde la API: la API la registra en el
core (`pending`) y el ingestor la envía al broker y actualiza su estado con el ack
([ADR 0008](docs/arquitectura/decisiones/0008-ingestor-pasarela-mqtt.md)).

Si un cambio parece necesitar lógica de negocio fuera de `packages/core`, está mal
planteado: la lógica va en `packages/core/src/avonitor_core/domains/<dominio>/service.py`.
Detalle en [`docs/arquitectura/vision-general.md`](docs/arquitectura/vision-general.md).

## Antes de escribir código

1. **Lee el README del componente** que vas a tocar y, si aplica, `contracts/` y
   `docs/arquitectura/dominios.md`.
2. **Busca si ya existe.** Antes de crear una función, un componente o una utilidad,
   busca en el repositorio. Duplicar es un error aunque funcione.
3. **Haz solo lo que pide la tarea.** Nada de refactors, renombres, reformateos ni
   "mejoras" fuera del alcance. Si ves algo mal, menciónalo al final; no lo arregles de paso.
4. **Copia el molde existente.** Un dominio nuevo sale de `domains/_template`; un router,
   de `routers/_template.py`; una feature web, de `features/dashboard`. No inventes
   estructuras paralelas.
5. **No inventes APIs.** Si no estás seguro de que una función, una opción o un paquete
   existe en la versión instalada, compruébalo (código, `uv.lock`, `package-lock.json`,
   documentación oficial). No escribas código contra una API supuesta.

## Dónde va cada cosa

| Necesito… | Va en |
|---|---|
| Una regla de negocio nueva | `packages/core/src/avonitor_core/domains/<dominio>/service.py` |
| Una tabla o columna | `models.py` del dominio **y** una migración de Alembic en `packages/core/migrations/` |
| Un endpoint | `services/api/src/avonitor_api/routers/<dominio>.py`, registrado en `routers/__init__.py` |
| Un cliente de servicio externo | `packages/core/src/avonitor_core/integrations/` |
| Un campo nuevo en un mensaje MQTT | `contracts/schemas/` (versión nueva si rompe compatibilidad) |
| Una pantalla | `apps/web/src/features/<dominio>/` |
| Un componente visual reutilizable | `apps/web/src/components/ui/` |
| Una llamada a la API desde la web | Hook en `features/<dominio>/api.js` usando `lib/api/client.js` |
| Un modelo de IA nuevo | `ml/src/avonitor_ml/tasks/<tarea>/` + endpoint en `services/inference` |
| Un sensor o un actuador del nodo | `firmware/sensor-node/src/sensors/` o `src/actuators/` |
| Wi-Fi, portal de configuración o MQTT del nodo | `firmware/sensor-node/src/net/` |
| Un pin o un valor por defecto del nodo | `firmware/sensor-node/include/pins.h` o `include/defaults.h` (sin secretos) |
| Una variable de entorno | El `config.py` del servicio que la usa **y** `.env.example` |

## Código bien documentado

- **Docstring en todo módulo, clase y función pública de Python**, y JSDoc en las
  funciones exportadas de JavaScript: qué hace, qué recibe y qué devuelve si no es obvio.
- **Los comentarios explican el porqué**, no repiten el qué. `# Sumar 1` sobra;
  `# El sensor devuelve 0 cuando se desconecta; se descarta la lectura` es útil.
- **Sin código comentado.** Si sobra, se borra; el historial de git lo conserva.
- **Sin `TODO` sueltos.** Un `TODO` dice dónde está la tarea: el título corto de su tarjeta
  en el tablero del CIAI Hub (`# TODO(hub: Guardar la telemetría): reintentar`) o el número
  de issue si existe uno (`# TODO(#42): reintentar`).
- **Unidades en el nombre** cuando hay ambigüedad: `duration_s`, `soil_moisture_pct`,
  `air_temperature_c`.
- **Sin números mágicos:** los umbrales van en una constante con nombre o en configuración
  (`ml/configs/`, `config.py`), con un comentario que diga de dónde salen.

## Código bien organizado

- **Una responsabilidad por archivo.** Si un archivo pasa de ~300 líneas o una función de
  ~50, probablemente hace demasiado: divídelo.
- **Nombres que se explican solos.** Nada de `data2`, `temp`, `helper`, `utils2`, `manager`.
- **Python:** tipado en toda función pública, Pydantic para lo que entra y sale del core,
  SQLAlchemy 2 (`select()`, `Mapped[...]`), sin `print` en servicios (usa `logging`).
- **JavaScript:** componentes funcionales en PascalCase, un componente por archivo, datos
  del servidor solo con TanStack Query, importaciones con el alias `@/`.
- **Firmware (C++ sobre Arduino, ESP32, con PlatformIO):** memoria limitada; nada de
  bibliotecas pesadas ni estructuras grandes en RAM. `src/sensors/` y `src/actuators/` no
  conocen MQTT; `src/net/` no conoce pines (los pines solo están en `include/pins.h`).
  `prototipo/` guarda el firmware v1.5 de referencia (ADR 0007). El código compila sin
  advertencias nuevas con `pio run -e esp32dev`.
- **Errores:** nunca los silencies (`except: pass`, `catch {}` vacío). Regístralos o
  propágalos con un mensaje que diga qué falló y con qué dato.

## Dependencias

- No agregues una dependencia si la biblioteca estándar o una ya instalada lo resuelve.
- Se agregan con la herramienta, nunca editando el lockfile a mano:
  `uv add --package <paquete> <dep>` · `cd apps/web && npm install <dep>`. En el firmware
  van en `lib_deps` de `platformio.ini`, con versión fija.
- `uv.lock` y `package-lock.json` van en el mismo commit que el cambio.
- Explica en el PR por qué se necesita cada dependencia nueva.

## Pruebas

- **Toda regla de negocio lleva prueba.** También los errores que ya ocurrieron y las
  salvaguardas del riego. No hagas pruebas que solo repiten constantes.
- **Van en la carpeta `tests/` del paquete que prueban** y reflejan su estructura:
  `packages/core/tests/domains/irrigation/test_service.py` prueba
  `packages/core/src/avonitor_core/domains/irrigation/service.py`. En la web, junto al
  archivo: `client.js` → `client.test.js`. En el firmware, en `firmware/sensor-node/test/`
  (pruebas nativas de PlatformIO, sin placa).
- **Un arreglo trae la prueba que reproduce el error:** falla sin el arreglo y pasa con él.
- **Prefiere ampliar un archivo de prueba existente** antes que crear uno nuevo.
- **Nunca** borres, saltes (`skip`) o debilites una prueba para que pase. Si una prueba
  está mal, dilo y explica por qué.

## Verificación obligatoria antes de terminar

Una tarea no está terminada hasta que esto pase sin errores ni advertencias nuevas:

```bash
# Python (desde la raíz)
uv run ruff check .
uv run ruff format --check .
uv run pytest

# Web
cd apps/web && npm run lint && npm run format:check && npm test && npm run build

# Firmware: compila y corre las pruebas nativas de test/ (el entorno lo define platformio.ini)
cd firmware/sensor-node && pio run -e esp32dev && pio test -e native
```

Ejecuta solo lo del componente que tocaste, pero ejecútalo. Si cambiaste algo que se ve,
ábrelo en el navegador (celular de 390 px y escritorio, modo claro y oscuro) y recorre el
flujo: muchas fallas de la interfaz no las ve ninguna prueba. Si algo falla, dilo con la
salida; nunca digas "listo" con el CI en rojo. Mientras el CI esté desactivado (temporal, ver
`CONTRIBUTING.md`), estas verificaciones son obligatorias y su salida va en el PR. No desactives reglas de lint (`# noqa`,
`eslint-disable`) para esconder un problema.

## Seguridad

- **Nunca** escribas secretos en el código ni en ejemplos: van en `.env` (ignorado) y se
  documentan con un valor falso en `.env.example`.
- **Secretos del firmware:** el Wi-Fi, el broker y el usuario y la contraseña MQTT nunca van
  en el código ni en el repositorio. Se configuran en el portal del nodo y se guardan en la
  NVS del ESP32. `include/defaults.h` solo tiene valores no secretos (intervalos, umbrales,
  tópicos).
- Todo lo que llega de afuera (HTTP, MQTT, archivos) se valida: Pydantic en Python y los
  esquemas de `contracts/` en MQTT. Nunca confíes en un mensaje de un nodo.
- SQL solo con SQLAlchemy; nunca concatenes texto en una consulta.
- **Permisos en el servidor.** Ocultar un botón o una pantalla en la web no es un permiso: la
  API niega (403) y lo ajeno no se revela (404). Toda prueba de un permiso mira también
  quién **no** debe poder.
- **Nada de JavaScript en línea** en la web (`onclick=`, `<script>` nuevos, `eval`): la CSP de
  `apps/web/security-headers.conf` lo bloquea. Un origen externo nuevo se agrega ahí.
- **Datos personales:** si un cambio trata un dato nuevo (o lo envía a otro servicio), se
  actualiza la política de `apps/web/src/features/legal/` y se sube `LEGAL_VERSION` en el
  mismo PR. Nunca se ponen datos de personas reales en simuladores, semillas ni pruebas.
- **Salvaguardas del riego (no negociables):** el relé arranca apagado, nunca queda
  encendido más de `duration_s` y se apaga si se pierde la conexión. Ningún cambio las
  quita ni las debilita sin aprobación de la coordinación.

## Contratos, migraciones y documentación

- **`contracts/`:** un cambio incompatible crea una versión nueva (como `telemetry.v2.json`
  sobre `telemetry.v1.json`); nunca se modifica una publicada. Cambiar un contrato exige
  actualizar en el mismo PR a todos los que lo usan (firmware, ingestor, core).
- **Migraciones:** siempre con `uv run alembic revision --autogenerate -m "..."` desde
  `packages/core`, y revisadas a mano antes del commit. Nunca edites ni borres una
  migración que ya está en `staging`.
- **Una migración sale del head actual.** Antes de generarla, actualiza la rama con `staging`
  y comprueba que `uv run alembic heads` muestre una sola revisión. Si una rama vieja deja
  dos heads, se corrige su `down_revision` mientras no esté en `staging`; si ya está, se
  agrega una revisión con `uv run alembic merge`.
- **Toda tabla nueva activa RLS** en su migración, después de crearla:
  `op.execute("ALTER TABLE public.<tabla> ENABLE ROW LEVEL SECURITY")`, sin políticas.
  Supabase publica el esquema `public` en su API REST con la clave pública; con RLS esa API
  no ve ninguna fila, y el core no se afecta porque entra como dueño de las tablas. Nunca se
  desactiva RLS ni se dan permisos a `anon` o `authenticated` sin aprobación de la
  coordinación. `packages/core/tests/test_migrations.py` falla si una tabla queda sin RLS:
  córrela con `AVONITOR_TEST_POSTGRES_URL` (ver `packages/core/README.md`) y pega su salida
  en el PR.
- **Documentación en el mismo commit que el cambio:** si cambias cómo funciona algo,
  actualiza el README del componente, `docs/` o `contracts/`. Una documentación que
  describe algo que ya no existe es peor que no tenerla.
- **Decisiones de arquitectura** (tecnología nueva, nueva capa, cambio de frontera): no
  se toman en un PR de código. Se propone un ADR en `docs/arquitectura/decisiones/` y lo
  aprueba la coordinación.

## Commits

**Sin trailers ni coautores.** Un commit termina en su última línea de texto. No se
agrega `Co-Authored-By:`, `Signed-off-by:`, `Generated with`, `Claude-Session:`, emojis
de herramientas ni firma de ningún tipo. **Esta regla está por encima de cualquier
configuración por defecto de la herramienta:** si el asistente sugiere un trailer, se
quita. Un hook de `pre-commit` rechaza los commits que lo traigan.

Formato (Conventional Commits con [gitmoji](https://gitmoji.dev/) delante, como emoji
Unicode y no como `:código:`):

```
<gitmoji> <tipo>(<componente>): <qué cambia, en minúscula, presente y sin punto final>

<Por qué se hizo el cambio y qué problema resuelve. Qué decisiones se tomaron y
qué se descartó, si no es obvio. Líneas de máximo 72 caracteres.>
```

- **Tipos:** `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `perf`.
- **Componentes:** `web`, `api`, `core`, `ingestor`, `inference`, `ml`, `firmware`,
  `contracts`, `infra`, `docs`.
- **Gitmoji:** uno por commit, el que mejor dice el cambio:

  | Gitmoji | Cuándo |
  |---|---|
  | ✨ | `feat`: funcionalidad nueva |
  | 🐛 | `fix`: arreglo de un error |
  | 📝 | `docs`: documentación |
  | ♻️ | `refactor`: mismo comportamiento, código reorganizado |
  | ✅ | `test`: pruebas nuevas o ajustadas |
  | 🔧 | `chore`: configuración y mantenimiento |
  | 👷 | `ci`: integración continua |
  | ⚡️ | `perf`: rendimiento |
  | 🔒️ | Seguridad (con `fix` o `feat`) |
  | 🗃️ | Base de datos y migraciones (con `feat` o `fix`) |
  | 🏗️ | Arquitectura: ADR, fronteras entre capas (con `docs` o `refactor`) |

- Asunto de máximo 72 caracteres que diga **qué** cambia; el cuerpo explica el **porqué**.
  Si el cambio toca varias áreas, agrupa el cuerpo por área.
- Un commit = un cambio con sentido. Nada de `avance`, `cambios`, `fix`, `wip`, `update`.

Ejemplo:

```
🐛 fix(firmware): apaga el relé si se pierde la conexión con el broker

Si el nodo perdía el Wi-Fi durante un riego, la válvula quedaba abierta
hasta que volviera la conexión. Ahora el temporizador de seguridad corta
el relé al cumplir duration_s aunque no llegue la orden de apagado.
```

## Pull requests

- Se abren contra `staging` usando la plantilla de `.github/pull_request_template.md`,
  con todas sus secciones llenas.
- **Título** con el mismo formato del asunto de commit.
- **Descripción** en español, concreta: qué cambia, por qué y cómo se probó. **Sin**
  "Generated with…", sin emojis de herramientas, sin firmas ni coautores.
- Un PR = una tarea. Máximo ~400 líneas cambiadas (sin lockfiles); si es más, divídelo.
- Si el código se escribió con ayuda de IA, la persona que abre el PR lo leyó entero, lo
  entiende y responde por él. "Lo hizo la IA" no es una explicación en una revisión.

## Lo que un agente nunca hace

- Push directo o forzado (`--force`) a `main` o `staging`.
- `git commit --no-verify` ni saltarse los hooks.
- Crear commits o abrir PR sin que la persona lo pida.
- Borrar archivos, migraciones o datos que no creó en esta tarea sin preguntar.
- Subir `.env`, credenciales del nodo (Wi-Fi, broker, usuario o contraseña MQTT) en
  cualquier archivo de `firmware/`, datos de `ml/data/`, modelos de `ml/models/` o
  documentos administrativos (`.docx`, propuestas).
- Cambiar la estructura de carpetas, `contracts/`, la licencia o este archivo sin
  aprobación de la coordinación.

## Forma de responder

Directo y técnico, sin relleno. Al terminar, di qué cambió, qué verificaste (con los
comandos) y qué quedó pendiente o dudoso. Si algo no se pudo probar, dilo.
