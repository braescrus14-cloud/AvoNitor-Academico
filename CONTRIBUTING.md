# Reglas de trabajo del equipo

Estas reglas aplican a todo el Equipo de Desarrollo de AvoNitor. Si algo no está claro o
crees que una regla estorba, proponlo en la reunión o en un issue; no la saltes.

## 1. Organización

- **Coordinación:** define prioridades, reparte tareas, aprueba cambios de arquitectura y
  de `contracts/`, y es dueña del repositorio.
- **Responsable de componente:** cada componente (web, API/core, ingestor, ML, firmware)
  tiene un responsable que revisa sus PR y mantiene su README al día. Ver
  [`docs/equipo/roles.md`](docs/equipo/roles.md).
- Todos pueden aportar en cualquier componente, pero el responsable revisa.
- Las tareas viven en el **tablero del proyecto en el CIAI Hub** (o en los issues de GitHub).
  Nadie trabaja en algo que no esté en una tarjeta asignada.
- **Seguimiento semanal:** cada miércoles antes de las 11:59 p. m. se entrega el informe en
  el CIAI Hub (qué hice, qué haré, bloqueos).
- Un bloqueo de más de un día se avisa en el grupo; no se espera a la reunión.

## 2. Ramas

```
main      ← producción: solo recibe PR desde staging (entregas y demos)
staging   ← integración antes de producción; aquí llegan todos los PR
dev/<nombre>                         dev/Papu_Julian (rama personal de cada desarrollador)
feature/<componente>-<descripcion>   feature/web-grafica-humedad
fix/<componente>-<descripcion>       fix/ingestor-reconexion-mqtt
docs/<descripcion>                   docs/guia-entorno-local
```

- Nadie hace push directo a `main` ni a `staging`.
- Cada desarrollador tiene su rama personal `dev/<nombre>`; no se borra al limpiar ramas.
- Una rama = una tarea. Ramas cortas: si pasa de una semana, divídela.
- Antes de abrir el PR, actualiza tu rama con `staging` (`git pull --rebase origin staging`).

## 3. Commits (Conventional Commits con gitmoji)

```
<gitmoji> <tipo>(<componente>): <qué cambia, en español y en presente>

✨ feat(web): agrega gráfica de humedad del suelo
🐛 fix(firmware): apaga el relé si se pierde la conexión MQTT
📝 docs(contracts): documenta el tópico de estado del nodo
```

- **Tipos:** `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `perf`.
- **Componentes:** `web`, `api`, `core`, `ingestor`, `inference`, `ml`, `firmware`,
  `contracts`, `infra`, `docs`.
- **Gitmoji** ([gitmoji.dev](https://gitmoji.dev/)), como emoji y no como `:código:`:
  ✨ `feat` · 🐛 `fix` · 📝 `docs` · ♻️ `refactor` · ✅ `test` · 🔧 `chore` y configuración ·
  👷 `ci` · ⚡️ `perf` · 🔒️ seguridad · 🗃️ base de datos · 🏗️ arquitectura. Detalle en
  [`AGENTS.md`](AGENTS.md#commits).
- Asunto de máximo 72 caracteres; el cuerpo explica el porqué.
- Commits pequeños y con sentido; nada de "cambios" o "avance".

## 4. Pull requests

- Se abren contra `staging` usando la plantilla.

> **Temporal (desde el 2026-11-14):** el CI de GitHub Actions está desactivado mientras se resuelve
> el pago de la cuenta. Mientras tanto, en lugar de «CI en verde», quien abre el PR corre en su equipo
> las verificaciones del componente que tocó (ver «Verificación» en `AGENTS.md`) y **pega la salida en
> «Cómo se probó»**. Quien revisa no aprueba sin esa salida. Al reactivar el CI, se quita esta nota.

- Requieren **1 aprobación** (del responsable del componente o de la coordinación) y el
  **CI en verde** (temporalmente, las verificaciones corridas a mano; ver la nota).
- Cambios en `contracts/`, `packages/core/.../db.py` o la estructura de carpetas: aprobación
  de la coordinación.
- Se fusionan con **squash merge**; el título del PR sigue el formato de commit.
- Quien revisa responde en máximo 2 días hábiles. Comentarios concretos y respetuosos.
- Máximo ~400 líneas cambiadas por PR (sin contar lockfiles). Si es más, divídelo.

## 5. Código

- **Idioma:** nombres de código (variables, funciones, tablas, endpoints) en **inglés**;
  documentación, comentarios, commits e issues en **español**.
- **Python:** `ruff check` y `ruff format` sin errores. Tipado en funciones públicas.
- **JavaScript:** `eslint` y `prettier` sin errores. Componentes en PascalCase.
- **Arquitectura:** respeta las fronteras de [`docs/arquitectura/`](docs/arquitectura/):
  la API no tiene reglas de negocio, el núcleo no conoce HTTP ni MQTT, la web solo habla
  con la API.
- Todo cambio de comportamiento lleva prueba.
- Todo cambio de base de datos va en una migración de Alembic; nunca a mano. Sale del head
  actual (`uv run alembic heads` muestra una sola revisión) y, si crea una tabla, le activa
  RLS para que la API pública de Supabase no la vea
  ([`packages/core/README.md`](packages/core/README.md)).

## 6. Qué nunca se sube

- Secretos: `.env`, contraseñas, tokens y las credenciales del nodo (Wi-Fi, broker y MQTT
  se configuran en su portal y se guardan en la NVS, nunca en el repositorio).
- Datos y modelos entrenados (van a Archivos del CIAI Hub o al Drive del equipo).
- Documentos administrativos o académicos (propuestas, formatos, `.docx`).
- Archivos generados: `node_modules/`, `.venv/`, `dist/`, cachés.

Si subes un secreto por error, avisa de inmediato a la coordinación para rotarlo; borrarlo
en otro commit no basta.

## 7. Definición de "terminado"

Una tarea está terminada cuando:
1. El PR está fusionado en `staging` con el CI en verde (mientras esté desactivado, con la
   salida de las verificaciones a mano en el PR).
2. Tiene pruebas y la documentación del componente está actualizada.
3. Se probó de punta a punta si toca más de un componente.
4. La tarjeta se movió a *Hecho* en el tablero.

## 8. Trabajo con asistentes de IA

Se puede programar con IA (Claude Code, Codex, Cursor, Copilot…), pero el agente debe
seguir [`AGENTS.md`](AGENTS.md) y quien abre el PR responde por cada línea. Los commits y PR
no llevan coautores, trailers ni firmas de herramientas; un hook los rechaza.

## 9. Convivencia

Respeto, puntualidad y comunicación. Se critica el código, no a las personas. Los aportes
de todos se reconocen en el historial del repositorio; el proyecto es del equipo.
