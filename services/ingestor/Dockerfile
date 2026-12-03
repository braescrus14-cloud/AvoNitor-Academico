# syntax=docker/dockerfile:1
# Construir desde la raíz:  docker build -f services/ingestor/Dockerfile -t avonitor-ingestor .
# No expone puertos: se conecta al broker MQTT_HOST:MQTT_PORT y a la BD de DATABASE_URL.

FROM python:3.12-slim-bookworm AS builder
COPY --from=ghcr.io/astral-sh/uv:0.9.30 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

COPY pyproject.toml uv.lock ./
COPY packages/core/pyproject.toml packages/core/
COPY services/ingestor/pyproject.toml services/ingestor/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-workspace --package avonitor-ingestor

COPY packages/core packages/core
COPY services/ingestor services/ingestor
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable --package avonitor-ingestor

FROM python:3.12-slim-bookworm
RUN useradd --system --uid 10001 --no-create-home avonitor
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER avonitor
# No expone HTTP: la salud es el latido que escribe mientras está conectado al broker
# (`avonitor_ingestor/health.py`). Sin broker, el contenedor queda `unhealthy`.
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-m", "avonitor_ingestor.health"]
CMD ["avonitor-ingestor"]
