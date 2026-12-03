# Modelos entrenados

Los artefactos (`.joblib`, `.onnx`, `.pt`) no van a git. Estructura esperada:

```
models/<tarea>/<versión>/
├── model.joblib
└── metadata.json   # versión, fecha, commit, features, feature_config, umbral, métricas
```

`feature_config` es la parte de `configs/irrigation.yaml` que hace falta para calcular las
features (listas de features, catálogo de variedades y umbrales de frío): con ella
`services/inference` sirve el modelo sin leer `ml/configs`. `train.py` la escribe al exportar.
Un modelo exportado antes (`irrigation-0.2.0`) se completa sin reentrenar, con la configuración
actual:

```bash
uv run --package avonitor-ml python -m avonitor_ml.tasks.irrigation.complete_metadata \
  ml/models/irrigation/irrigation-0.2.0
```

El comando se niega si las features de la configuración no son las del modelo o si el
`metadata.json` ya trae un `feature_config` distinto; si ya lo trae igual, no cambia nada.

Registra aquí cada versión publicada y cuál usa la API.

| Versión | Modelo | Dataset | Métricas | Estado |
|---|---|---|---|---|
| `irrigation-0.2.0` | Gradient Boosting, 38 features, umbral en `metadata.json` | `simulated-v2` | [`reports/irrigation/irrigation-0.2.0/report.md`](../reports/irrigation/irrigation-0.2.0/report.md) | Entrenado con datos simulados; lo sirve `services/inference` (con `complete_metadata`) |
