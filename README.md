# AvoNitor 🥑

**Monitoreo inteligente de cultivos de aguacate.** Sensores IoT miden el suelo y el
ambiente, un modelo de inteligencia artificial decide si conviene regar y el sistema
controla el riego y avisa ante condiciones de riesgo. Empezamos por el riego; después
vienen plagas, bacterias y enfermedades.

Proyecto del Equipo de Desarrollo de AvoNitor en el CIAI (Unidades Tecnológicas de Santander).

---

## Cómo está armado el proyecto

Es un **monorepo**: todo el código vive aquí, pero cada parte es independiente, tiene su
propio README y se puede desplegar en un servidor distinto.

```
AvoNitor/
├── apps/
│   └── web/              → Interfaz web (React). Lo que ve el usuario.
├── services/
│   ├── api/              → API REST (FastAPI). Solo HTTP: recibe, valida y responde.
│   ├── ingestor/         → Escucha a los sensores por MQTT y guarda sus datos.
│   └── inference/        → Sirve los modelos de IA ya entrenados.
├── packages/
│   └── core/             → LÓGICA DE NEGOCIO: dominios, reglas, base de datos, migraciones.
├── ml/                   → Entrenamiento y evaluación de modelos (notebooks, datasets, métricas).
├── firmware/
│   └── sensor-node/      → Código del ESP32 (C++ sobre Arduino): sensores y relé de riego.
├── contracts/            → Formato de los mensajes entre dispositivos y servidor (JSON Schema).
├── tools/
│   └── node-simulator/   → Simulador de nodos (telemetría y estado por MQTT, sin placa) y puente
│                           serie para usar un ESP32 por USB como nodo.
├── infra/                → Docker Compose (web, API, ingestor, inferencia y broker MQTT) y
│                           arranque local para pruebas (infra/local/start.sh).
├── docs/                 → Documentación: arquitectura, guías, hardware, decisiones, equipo.
└── .github/              → CI, plantillas de issues y PR, responsables de revisión.
```

### El recorrido de un dato

```
ESP32 mide ──MQTT──► ingestor ──► core guarda la lectura
                                   └─► core pide a inference "¿regar?" ──► sí
                                   └─► core genera la orden ──► ingestor ──MQTT──► ESP32 abre la válvula
web ──HTTP──► api ──► core ──► muestra lecturas, alertas y el estado del riego
```

### Las 4 reglas de la arquitectura

1. La **web** solo habla con la **API**.
2. La **API** no tiene reglas de negocio: llama al **core**.
3. El **core** no sabe de HTTP ni de MQTT, y es el único que toca la base de datos.
4. Los dispositivos y el servidor se hablan **solo** con los mensajes de `contracts/`.

Gracias a esto, quien hace la web puede trabajar con la API aunque no haya sensores, y quien
hace el firmware puede probar con el broker aunque no haya web. Más detalle en
[docs/arquitectura](docs/arquitectura/vision-general.md).

### Dónde trabaja cada rol

| Si trabajas en… | Tu carpeta | Empieza por leer |
|---|---|---|
| Interfaz web | `apps/web` | [apps/web/README.md](apps/web/README.md) |
| Backend | `packages/core` + `services/api` | [packages/core/README.md](packages/core/README.md) |
| IoT / firmware | `firmware/` + `services/ingestor` | [firmware/sensor-node/README.md](firmware/sensor-node/README.md) |
| Datos e IA | `ml/` + `services/inference` | [ml/README.md](ml/README.md) |
| Todos | `contracts/` | [contracts/README.md](contracts/README.md) |

## Tecnologías

| Parte | Tecnología |
|---|---|
| Web | JavaScript · React · Vite · TanStack Query · Recharts · Three.js (mapa 3D) |
| Backend | Python 3.12 · FastAPI · SQLAlchemy · Alembic · PostgreSQL |
| IoT | ESP32 · C++ (framework Arduino) · MQTT (Mosquitto) |
| IA | scikit-learn (se sirve Gradient Boosting; se compara con Árbol de Decisión y Random Forest) · PyTorch/YOLO para visión (futuro) |
| Clima | Open-Meteo |
| Herramientas | uv · ruff · pytest · npm · ESLint · Prettier · Vitest · Docker · GitHub Actions |

Por qué cada una: [docs/arquitectura/decisiones](docs/arquitectura/decisiones/README.md).

## Empezar

```bash
git clone https://github.com/Araxel19/AvoNitor.git && cd AvoNitor
git switch staging
cp .env.example .env
uv sync --all-packages
(cd apps/web && npm install)
docker compose -f infra/compose.yaml --env-file .env up -d mqtt
```

Para levantar toda la aplicación en contenedores (la base de datos es Supabase):
`docker compose -f infra/compose.yaml --env-file .env up -d --build` → http://localhost:8080.
Detalle en [infra/README.md](infra/README.md).

Guía completa (comandos del día a día, requisitos, problemas comunes):
[docs/guias/entorno-local.md](docs/guias/entorno-local.md). Para solo **probar** la
plataforma, sigue [Probar la plataforma en local](#probar-la-plataforma-en-local).

## Probar la plataforma en local

Un solo comando deja corriendo toda la plataforma en tu equipo, con datos de prueba, para
revisar la interfaz. No necesitas Supabase, sensores ni configurar nada a mano.

### 1. Instala esto una vez

| Programa | Versión | Cómo se instala |
|---|---|---|
| Git | reciente | https://git-scm.com. En Windows trae **Git Bash**, la consola que usa el script |
| Docker Desktop (o Podman en Linux) | reciente | https://www.docker.com/products/docker-desktop/. Ábrelo y espera a que diga *Engine running*. En Fedora y otros Linux sirve Podman con `podman-compose`: el script lo usa si no hay `docker` |
| Node.js | 22 o superior | https://nodejs.org (versión LTS) |
| uv | reciente | Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"`. macOS o Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

uv descarga Python solo, así que no hace falta instalarlo. Después de instalar, **cierra y
vuelve a abrir la consola** para que reconozca los programas nuevos.

> ⚠️ Clona el proyecto en una ruta **sin `:` ni caracteres raros**, por ejemplo
> `C:\Users\<tu-usuario>\proyectos\AvoNitor`. Los dos puntos rompen npm.

### 2. Descarga el proyecto

En **Git Bash** (Windows) o en la terminal (macOS o Linux):

```bash
git clone https://github.com/Araxel19/AvoNitor.git
cd AvoNitor
git switch staging     # o la rama que te indiquen para probar
```

Para traer cambios nuevos más adelante: `git pull`.

### 3. Arranca todo

Con Docker Desktop abierto, desde la carpeta `AvoNitor`:

```bash
bash infra/local/start.sh
```

**En Windows**, córrelo en **Git Bash**. Desde PowerShell, `bash` abre el de WSL y, si no hay
una distribución de Linux instalada, falla con `execvpe(/bin/bash) failed`. Para usar
PowerShell, llama al bash de Git:

```powershell
& "C:\Program Files\Git\bin\bash.exe" infra/local/start.sh
```

La primera vez tarda unos minutos, porque descarga las dependencias y la imagen de la base de
datos; después arranca en menos de un minuto. El script:

1. instala las dependencias (`uv sync` y `npm install`);
2. crea una base de datos PostgreSQL propia en Docker (`avonitor-local-db`, puerto 55432) y
   arranca el broker MQTT;
3. aplica las migraciones y carga los datos de prueba: la finca `finca-uts`, dos lotes, los
   nodos `nodo-01` y `nodo-02`, y los usuarios de abajo;
4. arranca la API, el ingestor, el simulador de nodos (manda lecturas cada 10 s), la
   inferencia si hay modelo y la web;
5. refresca el clima cada hora y la recomendación de riego cada 30 min, como en el servidor.

Queda corriendo en esa consola. **Ctrl+C apaga todo.** Tu archivo `.env` no se toca (si no
existe, se copia de `.env.example`).

| Opción | Para qué |
|---|---|
| `bash infra/local/start.sh --no-sim` | Sin el simulador: los nodos quedan «sin conexión» |
| `bash infra/local/start.sh --placa` | Para una placa ESP32 real: abre el broker a la red y «Conectar nodo» da su código ([guía](docs/guias/entorno-local.md#4-probar-una-placa-esp32-real)) |
| `API_PORT=8001 WEB_PORT=5174 bash infra/local/start.sh` | Otros puertos, si el 8000 o el 5173 están ocupados |

### 4. Entra

| Qué | Dirección |
|---|---|
| La plataforma | http://localhost:5173 |
| La API con su documentación (Swagger) | http://localhost:8000/docs |

| Usuario | Contraseña | Rol |
|---|---|---|
| `admin@example.test` | `clave-de-prueba-123` | Administrador: ve todo, incluido **Sistema** |
| `agricultor@example.test` | `clave-de-prueba-123` | Agricultor: solo ve `finca-uts` y no entra a **Sistema** |

Son usuarios ficticios que solo existen en la base local. Prueba cada pantalla con los dos.

### 5. Qué se puede probar hoy

| Pantalla | Estado |
|---|---|
| Inicio público, ingreso y cierre de sesión | ✅ |
| **Finca** (al entrar): croquis 3D y 2D, nodos en vivo, resumen, clima, recomendación del modelo por nodo y gráficas | ✅ Sin el modelo entrenado, la recomendación dice «sin modelo» y por qué |
| **Nodos**, **Registro de pH** e **Histórico** | ✅ El histórico descarga en CSV el periodo de un nodo |
| **Sistema › Servicio climático**, **Fincas y nodos** y **Sensores** (solo admin) | ✅ |
| **Sistema › Levantamiento** (solo admin) | ✅ Marca la finca con el GPS del celular; el GPS solo funciona en `localhost` o con HTTPS |
| **Alertas** | ✅ Nodo desconectado o sin datos por más de 10 min, y riego que terminó mal (vencido, rechazado o cortado), y lecturas fuera de umbral (suelo seco o saturado, helada, calor, aire muy seco; umbrales [PROVISIONAL] de `umbrales.md`), con «vista» y «resuelta» |
| **Sistema › Usuarios** (solo admin) | ✅ Lista, crea con contraseña temporal, edita y quita |
| **Análisis** | ⚠️ «Analizar ahora» y el historial funcionan. La ficha del modelo aparece cuando hay un modelo vigente (`avonitor-register-model`); sin él, la pantalla lo explica |
| **Riego** | ✅ Encender, apagar, válvula, modo automático, bombas (las da de alta y cambia el admin) e historial, con el simulador respondiendo como el nodo. Con el modo automático, el análisis de cada 30 min riega solo si el modelo lo recomienda y el suelo está bajo el disparo del nodo |
| **Reportes** | ✅ Genera el reporte de un periodo, lo compara por nodo y lo descarga en CSV |

**Qué revisar en cada pantalla, qué no debe dejar hacer y cómo reportar un error:**
[docs/guias/pruebas-interfaz.md](docs/guias/pruebas-interfaz.md).

Si algo falla, anota la pantalla, el usuario, los pasos y una captura. Los logs de cada
servicio están en la carpeta `.dev-logs/` (`api.log`, `web.log`, `ingestor.log`…); adjunta el
que corresponda.

### Problemas comunes

| Mensaje | Qué hacer |
|---|---|
| `No encuentro uv` (o `npm`, `docker`) | Instálalo (paso 1) y abre una consola nueva |
| `Docker no responde` | Abre Docker Desktop y espera a que diga *Engine running* |
| `El broker no arrancó; lo detuve` | El script muestra las últimas líneas de Mosquitto. En Fedora, «Unable to open config file» era SELinux: `infra/compose.yaml` ya monta la configuración con `z` |
| `El puerto 8000 ya está en uso` | Hay otra copia corriendo: ciérrala, o usa `API_PORT=8001` (y `WEB_PORT`) |
| La página queda en blanco o no carga datos | Recarga con Ctrl+F5 y revisa `.dev-logs/api.log` y la consola del navegador (F12) |
| Quiero empezar con la base vacía | Con el script apagado: `docker rm -f avonitor-local-db && docker volume rm avonitor-local-db` |

Al terminar, la base y el broker siguen en Docker (no ocupan casi nada). Para apagarlos:
`docker stop avonitor-local-db && docker compose -f infra/compose.yaml stop mqtt`.

### Sin backend: solo la interfaz con datos simulados

Para revisar el diseño sin levantar nada más: `VITE_USE_MOCKS=true` en el `.env` y
`cd apps/web && npm install && npm run dev`. Todas las pantallas responden con datos
inventados ([apps/web/README.md](apps/web/README.md)).

## Cómo trabajamos

- Ramas `feature/<componente>-<tarea>` que salen de `staging` (o la rama personal `dev/<nombre>`), PR contra `staging` con 1 aprobación y CI en verde (hoy, mientras el CI está desactivado, con
  las verificaciones corridas a mano y pegadas en el PR; ver `CONTRIBUTING.md`).
- Commits: `✨ feat(web): agrega gráfica de humedad` (gitmoji y Conventional Commits), sin coautores ni trailers.
- Tareas en el tablero del proyecto en el **CIAI Hub**; seguimiento semanal en el Hub, con cierre los jueves a las 23:59.

Lee las reglas completas antes de tu primer PR: **[CONTRIBUTING.md](CONTRIBUTING.md)**.
Si programas con un asistente de IA, este debe seguir **[AGENTS.md](AGENTS.md)**.

## Licencia

Software propietario. © 2026 Equipo de Desarrollo de AvoNitor. Todos los derechos
reservados. Ver [LICENSE](LICENSE).
