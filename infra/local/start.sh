#!/usr/bin/env bash
# Levanta AvoNitor completo en este equipo para probarlo: base de datos y broker en Docker,
# migraciones, datos de prueba, API, ingestor, simulador de nodos, inferencia (si hay modelo)
# y la web. Queda corriendo hasta Ctrl+C, que apaga todo lo que arrancó.
#
#   bash infra/local/start.sh            # desde la raíz del repositorio (Git Bash en Windows)
#   bash infra/local/start.sh --no-sim   # sin el simulador de nodos
#   bash infra/local/start.sh --placa    # para conectar una placa ESP32 real por Wi-Fi
#
# No toca tu .env: la configuración de esta sesión va en variables de entorno, que mandan
# sobre el .env en el core, la API y Vite. La base es un PostgreSQL local propio
# (contenedor avonitor-local-db, puerto 55432), aparte de Supabase y de cualquier otra base.
# Guía completa: README.md, sección «Probar la plataforma en local».
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

# ─── Puertos y nombres (los puertos se pueden cambiar: API_PORT=8001 bash infra/local/start.sh) ─
API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-5173}"
INFERENCE_PORT="${INFERENCE_PORT:-8100}"
MQTT_PORT="${MQTT_PORT:-1883}"
DB_PORT="${DB_PORT:-55432}"
DB_CONTAINER=avonitor-local-db
# Nombre completo: Podman en modo estricto no adivina el registro de un nombre corto.
DB_IMAGE=docker.io/library/postgres:16.4
# Contraseña de una base que solo escucha en 127.0.0.1 y solo tiene datos de prueba.
DB_PASSWORD=avonitor-local
MODEL_DIR="ml/models/irrigation/irrigation-0.2.0"
# Cada cuánto se repiten las tareas programadas del servidor (infra/README.md).
RECOMMEND_EVERY_S=1800
WEATHER_EVERY_S=3600
SIMULATOR_INTERVAL_S=10

RUN_SIMULATOR=1
BOARD=0
for arg in "$@"; do
  case "$arg" in
    --no-sim) RUN_SIMULATOR=0 ;;
    --placa) BOARD=1 ;;
    -h | --help)
      sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Opción desconocida: $arg (usa --help)" >&2
      exit 2
      ;;
  esac
done

LOG_DIR="$ROOT/.dev-logs"
mkdir -p "$LOG_DIR"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[!]\033[0m %s\n' "$*"; }
fail() {
  printf '\033[1;31m[x]\033[0m %s\n' "$*" >&2
  exit 1
}

# ─── Requisitos ──────────────────────────────────────────────────
find_uv() {
  if command -v uv >/dev/null 2>&1; then
    command -v uv
    return
  fi
  # uv instalado con pip --user en Windows o con el instalador oficial, fuera del PATH.
  local candidates=("$HOME/.local/bin/uv" "$HOME/.local/bin/uv.exe" "$HOME/.cargo/bin/uv")
  if [[ -n "${APPDATA:-}" ]] && command -v cygpath >/dev/null 2>&1; then
    candidates+=("$(cygpath -u "$APPDATA")"/Python/Python3*/Scripts/uv.exe)
  fi
  local candidate
  for candidate in "${candidates[@]}"; do
    if [[ -x "$candidate" ]]; then
      echo "$candidate"
      return
    fi
  done
  return 1
}

UV="$(find_uv)" || fail "No encuentro uv. Instálalo: https://docs.astral.sh/uv/getting-started/installation/"
command -v npm >/dev/null 2>&1 || fail "No encuentro npm. Instala Node.js 22 o superior: https://nodejs.org"
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
((NODE_MAJOR >= 22)) || fail "La web necesita Node.js 22 o superior y tienes $(node --version): https://nodejs.org"
# Docker (Desktop en Windows y macOS) o Podman (Fedora y otros Linux): los dos entienden los
# mismos comandos. Se puede forzar uno con CONTAINER_CLI=podman.
if [[ -z "${CONTAINER_CLI:-}" ]]; then
  if command -v docker >/dev/null 2>&1; then
    CONTAINER_CLI=docker
  elif command -v podman >/dev/null 2>&1; then
    CONTAINER_CLI=podman
  else
    fail "No encuentro docker ni podman. Instala Docker Desktop: https://www.docker.com/products/docker-desktop/"
  fi
fi
"$CONTAINER_CLI" info >/dev/null 2>&1 ||
  fail "$CONTAINER_CLI no responde. Si es Docker Desktop, ábrelo y espera a que diga «Engine running»."
COMPOSE=("$CONTAINER_CLI" compose -f infra/compose.yaml --env-file .env)
command -v curl >/dev/null 2>&1 || fail "No encuentro curl."

port_busy() { (echo >"/dev/tcp/127.0.0.1/$1") >/dev/null 2>&1; }

# IP de este equipo en la red de la placa: Linux, macOS o Windows (Git Bash). Si hay varias
# redes puede elegir otra; por eso se puede dar con PLACA_HOST.
lan_ip() {
  local found=""
  if command -v ip >/dev/null 2>&1; then
    found="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "src") print $(i + 1)}')"
  fi
  if [[ -z "$found" ]] && command -v ipconfig >/dev/null 2>&1; then
    found="$(ipconfig getifaddr en0 2>/dev/null || true)"
    [[ -n "$found" ]] ||
      found="$(ipconfig 2>/dev/null | tr -d '\r' | awk -F': ' '/IPv4/ {print $2; exit}')"
  fi
  echo "$found"
}

for port in "$API_PORT" "$WEB_PORT"; do
  port_busy "$port" && fail "El puerto $port ya está en uso: ¿quedó AvoNitor corriendo en otra consola? Ciérrala y vuelve a intentar."
done

# ─── Configuración de esta sesión ────────────────────────────────
[[ -f .env ]] || {
  cp .env.example .env
  say "Creé .env a partir de .env.example."
}
# 127.0.0.1 y no localhost: en Windows, localhost prueba IPv6 primero y cada conexión tarda
# más de un minuto, porque los contenedores solo escuchan por IPv4.
export DATABASE_URL="postgresql+psycopg://avonitor:${DB_PASSWORD}@127.0.0.1:${DB_PORT}/avonitor"
export MQTT_HOST=127.0.0.1 MQTT_PORT="$MQTT_PORT" MQTT_USERNAME="" MQTT_PASSWORD=""
# El broker local no pide usuario: sin --placa escucha solo en este equipo, para que nadie en
# la misma red (la de una universidad, un café) le mande órdenes de riego a una placa. Con
# --placa se abre a la red y «Conectar nodo» arma el código con la IP de este equipo (ADR 0014).
export NODE_MQTT_HOST="" NODE_MQTT_PORT="$MQTT_PORT" NODE_MQTT_CA_CERT=""
export MQTT_BIND=127.0.0.1 MQTT_PUBLISHED_PORT="$MQTT_PORT"
if [[ "$BOARD" == 1 ]]; then
  NODE_MQTT_HOST="${PLACA_HOST:-$(lan_ip)}"
  [[ -n "$NODE_MQTT_HOST" ]] ||
    fail "No encontré la IP de este equipo en la red. Dala así: PLACA_HOST=192.168.0.15 bash infra/local/start.sh --placa"
  MQTT_BIND=0.0.0.0
fi
# Id propio de la sesión MQTT: si otro ingestor usa el mismo, el broker desconecta a uno de los dos.
export MQTT_CLIENT_ID=avonitor-ingestor-local
export API_ENV=development
export API_CORS_ORIGINS="http://localhost:${WEB_PORT},http://127.0.0.1:${WEB_PORT}"
export INFERENCE_URL="http://127.0.0.1:${INFERENCE_PORT}"
export VITE_API_URL="http://localhost:${API_PORT}"
export VITE_USE_MOCKS=false
# Los logs de Python con tildes se ven bien en la consola de Windows.
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8

# ─── Dependencias ────────────────────────────────────────────────
say "Instalando dependencias de Python (uv sync)…"
"$UV" sync --all-packages --quiet
say "Instalando dependencias de la web (npm install)…"
(cd apps/web && npm install --no-audit --no-fund --loglevel=error)

# ─── Base de datos y broker ──────────────────────────────────────
if "$CONTAINER_CLI" container inspect "$DB_CONTAINER" >/dev/null 2>&1; then
  "$CONTAINER_CLI" start "$DB_CONTAINER" >/dev/null
else
  say "Creando la base de datos local ($DB_CONTAINER, puerto $DB_PORT)…"
  "$CONTAINER_CLI" run -d --name "$DB_CONTAINER" \
    -e POSTGRES_USER=avonitor -e POSTGRES_PASSWORD="$DB_PASSWORD" -e POSTGRES_DB=avonitor \
    -p "127.0.0.1:${DB_PORT}:5432" -v "${DB_CONTAINER}:/var/lib/postgresql/data" \
    "$DB_IMAGE" >/dev/null
fi
say "Esperando a PostgreSQL…"
for _ in $(seq 1 60); do
  "$CONTAINER_CLI" exec "$DB_CONTAINER" pg_isready -U avonitor -d avonitor >/dev/null 2>&1 && break
  sleep 1
done
"$CONTAINER_CLI" exec "$DB_CONTAINER" pg_isready -U avonitor -d avonitor >/dev/null 2>&1 ||
  fail "PostgreSQL no arrancó. Revisa: $CONTAINER_CLI logs $DB_CONTAINER"

if port_busy "$MQTT_PORT"; then
  say "Ya hay un broker MQTT en el puerto $MQTT_PORT; lo uso."
  [[ "$BOARD" == 0 ]] ||
    warn "Si ese broker no arrancó con --placa, solo escucha en este equipo: detenlo ($CONTAINER_CLI compose -f infra/compose.yaml stop mqtt) y vuelve a correr esto."
else
  say "Arrancando el broker MQTT (Mosquitto)…"
  # Al log: podman-compose avisa en la consola de servicios que no se piden (ingestor…).
  "${COMPOSE[@]}" up -d mqtt >"$LOG_DIR/broker.log" 2>&1 || true
  for _ in $(seq 1 30); do
    port_busy "$MQTT_PORT" && break
    sleep 1
  done
  if ! port_busy "$MQTT_PORT"; then
    # Con `restart: unless-stopped` un broker que no arranca se reinicia sin fin (y en Fedora
    # cada intento es una alerta de SELinux): se detiene antes de salir.
    "${COMPOSE[@]}" logs --tail 5 mqtt >&2 || true
    "${COMPOSE[@]}" stop mqtt >/dev/null 2>&1 || true
    fail "El broker no arrancó; lo detuve. Revisa: $CONTAINER_CLI compose -f infra/compose.yaml logs mqtt"
  fi
fi

# ─── Migraciones y datos de prueba ───────────────────────────────
say "Aplicando migraciones…"
(cd packages/core && "$UV" run alembic upgrade head >"$LOG_DIR/migrations.log" 2>&1) ||
  fail "Fallaron las migraciones: $LOG_DIR/migrations.log"
say "Cargando los datos de prueba…"
"$UV" run python infra/local/seed.py >"$LOG_DIR/seed.log" 2>&1 ||
  fail "Fallaron los datos de prueba: $LOG_DIR/seed.log"

# ─── Servicios ───────────────────────────────────────────────────
PIDS=()
NAMES=()

start_service() {
  local name="$1"
  shift
  "$@" >"$LOG_DIR/$name.log" 2>&1 &
  PIDS+=("$!")
  NAMES+=("$name")
}

# En Windows, matar el proceso de bash no alcanza a los hijos (uv → python, npm → node):
# taskkill /T baja el árbol completo.
kill_tree() {
  local pid="$1"
  if [[ -r "/proc/$pid/winpid" ]]; then
    taskkill //F //T //PID "$(cat "/proc/$pid/winpid")" >/dev/null 2>&1 || true
  else
    pkill -TERM -P "$pid" 2>/dev/null || true
    kill "$pid" 2>/dev/null || true
  fi
}

STOPPING=0
cleanup() {
  [[ "$STOPPING" == 1 ]] && return
  STOPPING=1
  echo
  say "Apagando…"
  local index
  for index in "${!PIDS[@]}"; do
    [[ -n "${PIDS[$index]}" ]] && kill_tree "${PIDS[$index]}"
  done
  say "Listo. La base y el broker siguen en $CONTAINER_CLI; para apagarlos:"
  echo "    $CONTAINER_CLI stop $DB_CONTAINER && $CONTAINER_CLI compose -f infra/compose.yaml stop mqtt"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

wait_for() {
  local url="$1" name="$2"
  for _ in $(seq 1 90); do
    curl -sf -o /dev/null -m 2 "$url" && return 0
    sleep 1
  done
  fail "$name no respondió en $url. Revisa $LOG_DIR/$name.log"
}

say "Arrancando la API…"
start_service api "$UV" run --package avonitor-api uvicorn avonitor_api.main:app \
  --host 127.0.0.1 --port "$API_PORT"
wait_for "http://127.0.0.1:${API_PORT}/api/v1/health" api

if [[ -f "$MODEL_DIR/model.joblib" ]]; then
  export IRRIGATION_MODEL_DIR="$MODEL_DIR"
  say "Arrancando la inferencia con $MODEL_DIR…"
  start_service inference "$UV" run --package avonitor-inference uvicorn \
    avonitor_inference.main:app --host 127.0.0.1 --port "$INFERENCE_PORT"
  # La primera vez lo registra; las siguientes ya existe y el comando lo dice en el log.
  "$UV" run --package avonitor-core avonitor-register-model "$MODEL_DIR/metadata.json" \
    >>"$LOG_DIR/seed.log" 2>&1 && say "Modelo registrado." || true
else
  warn "No hay modelo en $MODEL_DIR: las recomendaciones se guardan «sin modelo» (ver README)."
fi

say "Arrancando el ingestor…"
start_service ingestor "$UV" run --package avonitor-ingestor avonitor-ingestor
if [[ "$RUN_SIMULATOR" == 1 ]]; then
  say "Arrancando el simulador de nodos (nodo-01 y nodo-02, cada ${SIMULATOR_INTERVAL_S} s)…"
  start_service simulator "$UV" run --package avonitor-node-simulator avonitor-node-simulator \
    --nodes nodo-01,nodo-02 --interval-s "$SIMULATOR_INTERVAL_S"
fi

# Lo que en el servidor hace cron (infra/README.md): clima cada hora y recomendación cada
# 30 min. La primera vuelta corre ya, para que la web tenga datos desde el inicio.
scheduled_tasks() {
  local elapsed=0
  while true; do
    if ((elapsed % WEATHER_EVERY_S == 0)); then
      "$UV" run --package avonitor-core avonitor-refresh-weather || true
    fi
    if ((elapsed % RECOMMEND_EVERY_S == 0)); then
      "$UV" run --package avonitor-core avonitor-recommend || true
    fi
    sleep 60
    elapsed=$((elapsed + 60))
  done
}
start_service tasks scheduled_tasks

say "Arrancando la web…"
start_service web bash -c "cd apps/web && exec npm run dev -- --port $WEB_PORT --strictPort"
wait_for "http://localhost:${WEB_PORT}" web

cat <<EOF

  ┌───────────────────────────────────────────────────────────────┐
    AvoNitor está corriendo.

    Web ........ http://localhost:${WEB_PORT}
    Swagger .... http://localhost:${API_PORT}/docs
    Logs ....... $LOG_DIR

    Usuarios de prueba (contraseña: clave-de-prueba-123)
      admin@example.test ......... administrador
      agricultor@example.test .... agricultor (solo ve finca-uts)
$(if [[ "$BOARD" == 1 ]]; then cat <<BOARD_NOTE

    Placa ESP32: broker en ${NODE_MQTT_HOST}:${MQTT_PORT}, abierto a esta red y sin contraseña.
      Web › Sistema › Conectar nodo › Preparar código, y pégalo en el portal de la placa.
      La placa y este equipo en la misma red Wi-Fi de 2,4 GHz; en Windows, el puerto
      ${MQTT_PORT} abierto en el firewall (docs/guias/entorno-local.md).
BOARD_NOTE
fi)

    Ctrl+C para apagar todo.
  └───────────────────────────────────────────────────────────────┘

EOF

# Si un servicio se cae, se avisa y el resto sigue corriendo.
while true; do
  for index in "${!PIDS[@]}"; do
    pid="${PIDS[$index]}"
    if [[ -n "$pid" ]] && ! kill -0 "$pid" 2>/dev/null; then
      warn "Se detuvo ${NAMES[$index]}. Revisa $LOG_DIR/${NAMES[$index]}.log"
      PIDS[index]=""
    fi
  done
  sleep 5
done
