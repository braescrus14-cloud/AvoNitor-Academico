# syntax=docker/dockerfile:1
# Construir desde la raíz:  docker build -f services/inference/Dockerfile -t avonitor-inference .
# Los modelos se montan como volumen (no se copian en la imagen); IRRIGATION_MODEL_DIR dice
# cuál se sirve (infra/compose.yaml).

FROM python:3.12-slim-bookworm AS builder
COPY --from=ghcr.io/astral-sh/uv:0.9.30 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

COPY pyproject.toml uv.lock ./
COPY services/inference/pyproject.toml services/inference/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-workspace --package avonitor-inference

COPY services/inference services/inference
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable --package avonitor-inference

FROM python:3.12-slim-bookworm
RUN useradd --system --uid 10001 --no-create-home avonitor
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER avonitor
EXPOSE 8100
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8100/health', timeout=3)"]
CMD ["uvicorn", "avonitor_inference.main:app", "--host", "0.0.0.0", "--port", "8100"]
