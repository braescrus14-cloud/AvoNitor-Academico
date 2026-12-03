# Machine learning

- **Criterios de etiquetado (v1):** la regla R1-R6, sus casos límite y el dataset sintético
  basado en la regla. Están en [`etiquetado.md`](etiquetado.md). Hoy son la línea base.
- **Simulador y dataset v2:** clima real de Santander, fincas, suelos, sensores con fallas y
  etiqueta de balance hídrico. Están en [`simulacion.md`](simulacion.md).
- **Modelos y resultados:** comparación del Árbol de Decisión, Random Forest, Gradient Boosting y
  la regresión logística, resultados por escenario, experimentos, enfoque causal y lo que falta
  para producción. Están en [`modelos.md`](modelos.md).
- **Revisión del modelo de riego (2026-11-26):** diagnóstico de `irrigation-0.2.0`, alternativas
  (MLP, árboles legibles, ventana cruda), afinarlo con datos del piloto, plan de reentrenamiento y
  escalabilidad a muchos nodos. Está en [`revision-modelo-riego.md`](revision-modelo-riego.md).
- **Calidad de la lectura:** el detector `quality` (sonda pegada, suelta o saturada, saltos,
  LDR y sensor del aire), cómo se midió y por qué la validación del riego no entró. Está en
  [`calidad-lectura.md`](calidad-lectura.md) (ADR 0013).
- **Decisión:** [ADR 0010](../arquitectura/decisiones/0010-modelo-riego-balance-hidrico.md)
  [PROPUESTO].
- **Lecturas reales:** el modo recolección del firmware y `serial_collector` guardan lecturas de
  laboratorio en `ml/data/raw/irrigation/node-readings/` ([`ml/data/README.md`](../../ml/data/README.md)).
  Todavía no se usan para entrenar ni evaluar: las cifras de `modelos.md` son de datos simulados.
- **Informe de cada entrenamiento:** `ml/reports/irrigation/<versión>/` (`report.md`,
  `metrics.json` y `experiments.md`).

El código está en [`ml/`](../../ml/README.md).
