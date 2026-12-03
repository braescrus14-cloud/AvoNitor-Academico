# 0002 · Stack tecnológico

**Estado:** aceptada · 2026-09-24 · la fila *Firmware* queda reemplazada por el [ADR 0007](0007-firmware-en-cpp.md) (C++); la mención a Neon de la fila *Base de datos*, por el [ADR 0009](0009-base-de-datos-supabase.md) (Supabase)

## Contexto
El equipo trabajará con Python y JavaScript. El proyecto combina IoT, una API, una web y
modelos de IA que luego incluirán visión por computador (plagas, enfermedades).

## Decisión

| Necesidad | Elección | Por qué |
|---|---|---|
| Firmware | **MicroPython** en ESP32 | Mismo lenguaje que el backend; drivers de DHT22 y BH1750 disponibles |
| Comunicación con nodos | **MQTT** (Mosquitto) | Ligero, bidireccional (lecturas y órdenes), escala a muchos nodos |
| Backend | **Python + FastAPI** | Mismo lenguaje que el ML, validación con Pydantic, documentación OpenAPI automática |
| Base de datos | **PostgreSQL** (Neon en la nube) + SQLAlchemy 2 + Alembic | Relacional, gratuito, migraciones versionadas |
| ML | **scikit-learn** (tabular) · PyTorch/Ultralytics (visión, futuro) | Árbol de Decisión y Random Forest; YOLO para plagas |
| Clima | **Open-Meteo** | Gratuito, sin clave, con precipitación y probabilidad de lluvia |
| Web | **React + Vite** (JavaScript), TanStack Query, Recharts | Ecosistema grande, rápido, gráficas listas |
| Herramientas | uv, ruff, pytest · npm, ESLint, Prettier, Vitest · GitHub Actions | Rápidas y con una sola configuración |

## Consecuencias
- Firmware en MicroPython es menos eficiente que C++; si hiciera falta (bajo consumo,
  cámara), un nodo puede reescribirse con PlatformIO sin afectar al resto gracias a `contracts/`.
- JavaScript sin TypeScript: se compensa con ESLint y con la documentación OpenAPI.
