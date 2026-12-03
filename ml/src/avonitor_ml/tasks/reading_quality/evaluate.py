"""Mide el detector `quality` de `services/inference` con la simulación de riego.

    uv run --package avonitor-ml python -m avonitor_ml.tasks.reading_quality.evaluate

Corre la simulación de `ml/configs/irrigation_simulation.yaml` con lo que cambia
`ml/configs/reading_quality.yaml` (fincas, días, clima sintético), inyecta las fallas que el
escenario no simula (`inject.py`) y, por revisión, cuenta:

- **detectados:** episodios de la falla con al menos una detección mientras dura o hasta
  `tolerance_h` horas después;
- **demora:** horas desde que empieza la falla hasta la primera detección (mediana);
- **falsas alarmas:** episodios de detección sin ninguna falla real cerca (de ningún tipo, ni
  el nodo caído), por nodo y por día;
- **confusiones:** detecciones durante otra falla real; no son falsa alarma, pero dicen que la
  revisión se dispara por otra causa.

Imprime la tabla en Markdown; `docs/ml/calidad-lectura.md` guarda la de la versión servida.
"""

import argparse
import copy
from dataclasses import dataclass

import numpy as np

from avonitor_inference.reading_quality import CHECKS, MODEL_VERSION, NodeSeries, check_series
from avonitor_ml.common.config import load_task_config
from avonitor_ml.tasks.irrigation.simulation.features import hourly_inputs
from avonitor_ml.tasks.irrigation.simulation.scenario import run_simulation
from avonitor_ml.tasks.reading_quality.inject import FaultySeries, build

HOURS_PER_DAY = 24


@dataclass(frozen=True)
class CheckScore:
    """Resultado de una revisión en toda la simulación."""

    name: str
    episodes: int
    detected: int
    median_delay_h: float | None
    false_alarms: int
    confusions: int
    false_alarms_per_node_day: float

    @property
    def recall(self) -> float | None:
        """Fracción de episodios detectados; `None` si la falla no ocurrió."""
        return self.detected / self.episodes if self.episodes else None


def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Tramos `(inicio, fin)` (fin incluido) donde `mask` es verdadero, en un eje."""
    padded = np.concatenate(([False], mask, [False]))
    edges = np.flatnonzero(padded[1:] != padded[:-1])
    return [(int(start), int(end) - 1) for start, end in zip(edges[::2], edges[1::2], strict=True)]


def detections(series: FaultySeries) -> dict[str, np.ndarray]:
    """Máscaras `(fincas, horas)` de cada revisión, corriendo el detector finca por finca."""
    n_sites = series.soil_pct.shape[0]
    found = {name: np.zeros(series.soil_pct.shape, dtype=bool) for name in CHECKS}
    for site in range(n_sites):
        masks = check_series(
            NodeSeries(
                soil_pct=series.soil_pct[site],
                temperature_c=series.temperature_c[site],
                humidity_pct=series.humidity_pct[site],
                light=series.light[site],
                rain_mm=series.rain_mm[site],
                irrigated=series.irrigated[site],
                utc_hour=series.utc_hour[site],
            )
        )
        for name in CHECKS:
            found[name][site] = masks[name]
    return found


def score(
    name: str,
    found: np.ndarray,
    truth: np.ndarray,
    any_fault: np.ndarray,
    tolerance_h: int,
) -> CheckScore:
    """Cuenta detectados, demoras, falsas alarmas y confusiones de una revisión."""
    n_sites, n_hours = truth.shape
    episodes = detected = false_alarms = confusions = 0
    delays: list[int] = []
    for site in range(n_sites):
        for start, end in runs(truth[site]):
            episodes += 1
            hits = np.flatnonzero(found[site, start : min(n_hours, end + tolerance_h + 1)])
            if hits.size:
                detected += 1
                delays.append(int(hits[0]))
        for start, end in runs(found[site]):
            low, high = max(0, start - tolerance_h), min(n_hours, end + tolerance_h + 1)
            if truth[site, low:high].any():
                continue
            if any_fault[site, low:high].any():
                confusions += 1
            else:
                false_alarms += 1
    node_days = n_sites * n_hours / HOURS_PER_DAY
    return CheckScore(
        name=name,
        episodes=episodes,
        detected=detected,
        median_delay_h=float(np.median(delays)) if delays else None,
        false_alarms=false_alarms,
        confusions=confusions,
        false_alarms_per_node_day=false_alarms / node_days,
    )


def evaluate(config: dict, irrigation_simulation: dict) -> list[CheckScore]:
    """Simula, inyecta las fallas y mide cada revisión."""
    simulation_config = copy.deepcopy(irrigation_simulation)
    simulation_config |= {"climate_source": config["climate_source"], "days": config["days"]}
    simulation = run_simulation(simulation_config, seed=config["seed"], sites_count=config["sites"])
    series = build(simulation, hourly_inputs(simulation), config["inject"], seed=config["seed"])
    found = detections(series)
    any_fault = np.logical_or.reduce([*series.truth.values(), simulation.faults.node_offline])
    return [
        score(name, found[name], series.truth[name], any_fault, config["tolerance_h"])
        for name in CHECKS
    ]


def _cell(value: float | None, pattern: str) -> str:
    return "—" if value is None else pattern.format(value).replace(".", ",")


def markdown(scores: list[CheckScore], config: dict) -> str:
    """Tabla de resultados en Markdown, con los números en formato de Colombia."""
    limit = config["max_false_alarms_per_node_day"]
    lines = [
        f"Detector `{MODEL_VERSION}` · {config['sites']} nodos × {config['days']} días simulados"
        f" · semilla {config['seed']} · tolerancia {config['tolerance_h']} h",
        "",
        "| Revisión | Episodios | Detectados | Demora mediana | Falsas alarmas | Por nodo y día |"
        " Confusiones |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in scores:
        flag = " ⚠️" if item.false_alarms_per_node_day > limit else ""
        lines.append(
            f"| `{item.name}` | {item.episodes} | {_cell(item.recall, '{:.0%}')} "
            f"| {_cell(item.median_delay_h, '{:.0f} h')} | {item.false_alarms} "
            f"| {_cell(item.false_alarms_per_node_day, '{:.3f}')}{flag} | {item.confusions} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Corre la evaluación e imprime la tabla. Sale con 1 si una revisión pasa el límite de
    falsas alarmas de `reading_quality.yaml`."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sites", type=int, help="Fincas simuladas (por defecto, las del YAML).")
    parser.add_argument("--days", type=int, help="Días simulados (por defecto, los del YAML).")
    args = parser.parse_args(argv)
    config = load_task_config("reading_quality")
    config |= {key: value for key, value in vars(args).items() if value is not None}
    scores = evaluate(config, load_task_config("irrigation_simulation"))
    print(markdown(scores, config))
    limit = config["max_false_alarms_per_node_day"]
    return 1 if any(item.false_alarms_per_node_day > limit for item in scores) else 0


if __name__ == "__main__":
    raise SystemExit(main())
