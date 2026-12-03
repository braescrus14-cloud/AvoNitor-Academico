import { useRef } from 'react';

import { Icon } from '@/components/ui/Icon';
import { TimeAgo } from '@/components/ui/TimeAgo';

import { ROUTE_HEIGHT, routePath, routeStops } from '../route';

/**
 * Recorrido de un análisis como una ruta en un mapa: sensores, clima, modelo y resultado son
 * paradas unidas por un camino. El tramo hasta la parada elegida va marcado; por los tramos al
 * día corren los datos y, mientras se analiza (`running`), corren más rápido. Cada parada dice
 * cuándo pasó por última vez y se toca (o se recorre con las flechas) para ver sus datos.
 *
 * @param {{
 *   steps: { key: string, icon: string, label: string, at?: string | null, ok: boolean, empty?: string }[],
 *   selected: string,
 *   onSelect: (key: string) => void,
 *   running?: boolean,
 * }} props
 */
export function AnalysisFlow({ steps, selected, onSelect, running = false }) {
  const buttons = useRef([]);
  const stops = routeStops(steps.length);
  const selectedIndex = steps.findIndex((step) => step.key === selected);
  const allOk = steps.every((step) => step.ok);

  function moveWithArrows(event, index) {
    const offset = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    const next = index + (offset ?? 0);
    if (!offset || next < 0 || next >= steps.length) return;
    event.preventDefault();
    onSelect(steps[next].key);
    buttons.current[next]?.focus();
  }

  return (
    <div className={running ? 'analysis-route is-running' : 'analysis-route'}>
      <p className="analysis-route__hint muted">
        <Icon name="crosshair" size={14} />
        Toque una parada para ver sus datos; con las flechas se recorre la ruta.
      </p>
      <div className="analysis-route__map">
        <svg
          className="analysis-route__road"
          viewBox={`0 0 100 ${ROUTE_HEIGHT}`}
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <path className="analysis-route__track" d={routePath(stops)} />
          <path className="analysis-route__done" d={routePath(stops, 0, selectedIndex)} />
          {allOk && <path className="analysis-route__flow" d={routePath(stops)} />}
        </svg>
        <ol className="analysis-route__stops">
          {steps.map((step, index) => (
            <li
              key={step.key}
              className={[
                'route-stop',
                step.ok ? 'is-ok' : 'is-stale',
                index <= selectedIndex && 'is-passed',
                step.key === selected && 'is-selected',
              ]
                .filter(Boolean)
                .join(' ')}
              style={{ left: `${stops[index].x}%`, top: `${stops[index].y}%` }}
            >
              <button
                ref={(element) => {
                  buttons.current[index] = element;
                }}
                type="button"
                className="route-stop__button"
                aria-current={step.key === selected ? 'step' : undefined}
                onClick={() => onSelect(step.key)}
                onKeyDown={(event) => moveWithArrows(event, index)}
              >
                <span key={step.at} className="route-stop__pin">
                  <Icon name={step.icon} size={20} />
                  <span className="route-stop__number">{index + 1}</span>
                </span>
                <span className="route-stop__text">
                  <strong>{step.label}</strong>
                  <span className="muted">
                    {step.at ? <TimeAgo value={step.at} /> : (step.empty ?? 'Sin datos')}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
