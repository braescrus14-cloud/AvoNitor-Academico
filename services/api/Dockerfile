# syntax=docker/dockerfile:1
# Construir desde la raíz del repositorio:  docker build -f services/api/Dockerfile -t avonitor-api .
# La configuración (DATABASE_URL, API_SECRET_KEY…) llega por variables de entorno al
# arrancar; ningún secreto se copia en la imagen.

FROM python:3.12-slim-bookworm AS builder
COPY --from=ghcr.io/astral-sh/uv:0.9.30 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

# Primero solo los manifiestos: la capa de dependencias se reutiliza mientras no cambie uv.lock.
COPY pyproject.toml uv.lock ./
COPY packages/core/pyproject.toml packages/core/
COPY services/api/pyproject.toml services/api/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-workspace --package avonitor-api

# --no-editable copia el código del workspace dentro del .venv, que así es autosuficiente.
COPY packages/core packages/core
COPY services/api services/api
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable --package avonitor-api

FROM python:3.12-slim-bookworm
# Commit de la versión; lo muestra `/api/v1/health` (lo pasa el despliegue de `infra/ciai/`).
ARG API_BUILD=dev
ENV API_BUILD=$API_BUILD
RUN useradd --system --uid 10001 --no-create-home avonitor
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
# Alembic se ejecuta con esta misma imagen (servicio `migrate` de infra/compose.yaml).
COPY packages/core/alembic.ini core/alembic.ini
COPY packages/core/migrations core/migrations
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER avonitor
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"]
# --proxy-headers: detrás del nginx de la web, la IP y el esquema reales llegan en X-Forwarded-*.
CMD ["uvicorn", "avonitor_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
