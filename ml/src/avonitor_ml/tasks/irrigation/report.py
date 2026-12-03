"""Escribe el informe del entrenamiento en `ml/reports/irrigation/<versión>/`.

- `metrics.json`: todo lo medido, para citarlo en `docs/ml/` o en el documento de grado.
- `report.md`: las mismas cifras en tablas legibles.
"""

import json
from pathlib import Path
from typing import Any

FDC_TARGET = 0.80  # exactitud y F1 mínimos del FDC (RNF-01/02)
TOP_FEATURES = 15
SCENARIO_KEYS = (
    "soil_texture", "management", "enso_phase", "near_water", "drought", "heatwave", "frost",
    "soil_stuck", "soil_disconnected", "node_offline", "pump_failure", "dht_type", "variety",
)  # fmt: skip
METRIC_COLUMNS = ("accuracy", "precision", "recall", "f1", "roc_auc", "average_precision", "brier")


def _metric_row(name: str, metrics: dict[str, Any], extra: list[str]) -> str:
    """Fila de tabla Markdown con las métricas de un predictor."""
    values = [f"{metrics[key]:.3f}" if key in metrics else "—" for key in METRIC_COLUMNS]
    return "| " + " | ".join([name, *extra, *values]) + " |"


def _comparison_table(run: dict[str, Any], chosen: str) -> list[str]:
    """Tabla de todos los candidatos y las líneas base en las fincas de prueba."""
    header = (
        "| Predictor | Features | AUC (VC) | F1 (VC) | Umbral | Exactitud | Precisión "
        "| Sensibilidad | F1 | AUC-ROC | AUC-PR | Brier |"
    )
    lines = [header, "|" + "---|" * 12]
    for name, metrics in run["baselines"].items():
        lines.append(_metric_row(f"Línea base: `{name}`", metrics, ["—", "—", "—", "—"]))
    for key, result in sorted(run["results"].items(), key=lambda item: -item[1]["cv_score"]):
        label = f"**`{key}`** (elegido)" if key == chosen else f"`{key}`"
        extra = [
            str(len(result["features"])),
            f"{result['cv_score']:.3f}",
            f"{result['cv_metrics']['f1']:.3f}",
            f"{result['threshold']:.2f}",
        ]
        lines.append(_metric_row(label, result["test_metrics"], extra))
    return lines


def _scenario_table(run: dict[str, Any], chosen: str) -> list[str]:
    """F1 del modelo elegido y de las líneas base en cada escenario."""
    lines = [
        "| Escenario | Filas | Positivos | F1 regla R1-R6 | F1 firmware | F1 modelo "
        "| Exactitud modelo |",
        "|---|---|---|---|---|---|---|",
    ]
    for key, values in run["slices"].items():
        if key.split("=")[0] not in SCENARIO_KEYS:
            continue
        lines.append(
            f"| {key} | {values['rows']} | {values['positive_share']:.2f} "
            f"| {values['rule_v1_f1']:.3f} | {values['firmware_v15_f1']:.3f} "
            f"| {values[f'{chosen}_f1']:.3f} | {values[f'{chosen}_accuracy']:.3f} |"
        )
    return lines


def _fdc_lines(run: dict[str, Any]) -> list[str]:
    """Comparación que pide el FDC: Árbol de Decisión frente a Random Forest."""
    lines = [
        "| Conjunto | Árbol: F1 / exactitud | Random Forest: F1 / exactitud | ¿Cumple 0,80? |",
        "|---|---|---|---|",
    ]
    for feature_set in sorted({value["feature_set"] for value in run["results"].values()}):
        tree = run["results"].get(f"decision_tree/{feature_set}")
        forest = run["results"].get(f"random_forest/{feature_set}")
        if not tree or not forest:
            continue
        t, f = tree["test_metrics"], forest["test_metrics"]
        meets = "sí" if min(f["f1"], f["accuracy"]) >= FDC_TARGET else "no"
        lines.append(
            f"| {feature_set} | {t['f1']:.3f} / {t['accuracy']:.3f} "
            f"| {f['f1']:.3f} / {f['accuracy']:.3f} | {meets} (RF) |"
        )
    return lines


def _markdown(
    run: dict[str, Any], chosen: str, config: dict[str, Any], summary: dict[str, Any]
) -> list[str]:
    """Líneas del informe en Markdown."""
    confusion = run["results"][chosen]["test_metrics"]["confusion_matrix"]
    top = list(run["importance"].items())[:TOP_FEATURES]
    return [
        f"# Informe del modelo de riego {config['training']['model_version']}",
        "",
        "Generado por `python -m avonitor_ml.tasks.irrigation.train`. Explicación de la "
        "metodología en [`docs/ml/modelos.md`](../../../../docs/ml/modelos.md).",
        "",
        f"- Dataset: {summary['rows']} decisiones de {summary['sites']} fincas, "
        f"{summary['positive_share']:.1%} con riego necesario.",
        f"- Prueba: {len(run['test_sites'])} fincas que el modelo no vio al entrenar.",
        f"- Modelo elegido (mejor AUC en validación cruzada entre los desplegables): `{chosen}`.",
        "",
        "## Comparación en las fincas de prueba",
        "",
        *_comparison_table(run, chosen),
        "",
        "## Árbol de Decisión frente a Random Forest (FDC)",
        "",
        *_fdc_lines(run),
        "",
        "## Matriz de confusión del modelo elegido",
        "",
        "| | Predice no regar | Predice regar |",
        "|---|---|---|",
        f"| **No hacía falta** | {confusion['true_negative']} | {confusion['false_positive']} |",
        f"| **Hacía falta** | {confusion['false_negative']} | {confusion['true_positive']} |",
        "",
        "## Por escenario",
        "",
        *_scenario_table(run, chosen),
        "",
        "## Features que más usa el modelo (caída del AUC al barajarlas)",
        "",
        "| Feature | Importancia |",
        "|---|---|",
        *[f"| `{name}` | {value:.4f} |" for name, value in top],
        "",
    ]


def write_report(
    run: dict[str, Any],
    chosen: str,
    config: dict[str, Any],
    summary: dict[str, Any],
    output_dir: Path,
) -> Path:
    """Escribe `metrics.json` y `report.md` y devuelve la carpeta."""
    version_dir = output_dir / config["training"]["model_version"]
    version_dir.mkdir(parents=True, exist_ok=True)
    results = {
        key: {name: value for name, value in result.items() if not name.startswith("_")}
        for key, result in run["results"].items()
    }
    metrics = {
        "model_version": config["training"]["model_version"],
        "chosen": chosen,
        "dataset": summary,
        "test_sites": run["test_sites"],
        "baselines": run["baselines"],
        "candidates": results,
        "scenarios": run["slices"],
        "importance": run["importance"],
    }
    (version_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    lines = _markdown(run, chosen, config, summary)
    (version_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return version_dir
