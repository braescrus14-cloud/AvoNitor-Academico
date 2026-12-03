# Machine learning (`ml/`)

Entrenamiento, evaluación y exportación de los modelos de IA. `services/inference` **solo
carga** los modelos ya entrenados; aquí se hace todo lo demás.

## Arrancar

```bash
cd ml
uv sync
uv run jupyter lab                                     # exploración
uv run python -m avonitor_ml.tasks.irrigation.dataset            # dataset v1 (etiqueta de la regla R1-R6)
uv run python -m avonitor_ml.tasks.irrigation.climate_sources    # descargar el clima real (una vez)
uv run python -m avonitor_ml.tasks.irrigation.simulated_dataset  # dataset v2 (simulador, balance hídrico)
uv run python -m avonitor_ml.tasks.irrigation.train              # comparar modelos y exportar el mejor
uv run python -m avonitor_ml.tasks.irrigation.experiments        # experimentos de sensor y ablación
uv run python -m avonitor_ml.tasks.irrigation.review_models      # revisión: alternativas al modelo (docs/ml/revision-modelo-riego.md)
uv run python -m avonitor_ml.tasks.irrigation.review_adaptation  # revisión: afinar con datos de un piloto simulado
uv run python -m avonitor_ml.tasks.irrigation.review_cold_start  # revisión: nodos recién instalados
uv run python -m avonitor_ml.tasks.irrigation.complete_metadata models/irrigation/irrigation-0.2.0  # feature_config de un modelo viejo
uv run python -m avonitor_ml.tasks.irrigation.serial_collector record --port COM3 --node-id nodo-lab-01  # lecturas reales del nodo por USB
uv run python -m avonitor_ml.tasks.irrigation.serial_collector note --node-id nodo-lab-01 "Riego a mano: 500 ml"  # anotar un evento
uv run python -m avonitor_ml.tasks.reading_quality.evaluate        # medir el detector de calidad de la lectura
uv run pytest
```

## Organización

```
ml/
├── configs/          # hiperparámetros y umbrales por tarea (YAML), nunca en el código
├── data/             # NO se sube a git (ver data/README.md)
│   ├── raw/          #   datos tal como llegan (exportes de la BD, CSV)
│   ├── external/     #   fuentes externas (clima, fichas agroclimáticas)
│   ├── interim/      #   limpiezas intermedias
│   └── processed/    #   datasets listos para entrenar
├── models/           # NO se sube a git: artefactos entrenados (ver models/README.md)
├── notebooks/        # exploración: NN-iniciales-tema.ipynb (01-jc-exploracion-humedad)
├── reports/          # métricas y gráficas que se citan en docs/
└── src/avonitor_ml/
    ├── common/       # configuración, rutas y paralelismo compartidos
    └── tasks/        # UNA carpeta por problema de IA
        ├── irrigation/   # clasificar riego recomendado / no recomendado
        └── reading_quality/  # medir el detector `quality` de la inferencia con fallas simuladas
```

## Tareas

| Tarea | Tipo | Estado |
|---|---|---|
| `irrigation` | Clasificación tabular: Árbol de Decisión y Random Forest (FDC), Gradient Boosting y regresión logística ([`docs/ml/modelos.md`](../docs/ml/modelos.md)) | `irrigation-0.2.0` (Gradient Boosting) entrenado solo con datos simulados y servido por `services/inference`; falta validarlo con lecturas reales |
| `reading_quality` | Base estadística por nodo (no entrenada), servida por `services/inference` ([`docs/ml/calidad-lectura.md`](../docs/ml/calidad-lectura.md)) | `quality-0.1.1` medido solo con la simulación; falta el piloto |
| `pest_detection` | Visión por computador (detección de plagas) | Futuro |
| `disease_detection` | Visión / tabular (bacterias, hongos) | Futuro |

Cada tarea tiene los mismos pasos: `dataset.py` (armar datos y etiquetas; en riego, el v1 con la
regla de `labeling.py` y el v2 con el simulador de `simulation/`, ver
[`docs/ml/etiquetado.md`](../docs/ml/etiquetado.md) y [`docs/ml/simulacion.md`](../docs/ml/simulacion.md)) → `train.py` →
`evaluate.py` (accuracy, precision, recall, F1, matriz de confusión) → exportar a
`models/<tarea>/<versión>/` con un `metadata.json`.

**Reglas:** los notebooks son para explorar; todo lo que se use para entrenar de verdad
pasa a `src/`. Cada modelo entregado a la API lleva versión, fecha, métricas y el commit
con que se entrenó.
