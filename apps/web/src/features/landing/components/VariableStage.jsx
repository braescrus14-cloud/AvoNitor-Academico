import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Icon } from '@/components/ui/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { formatNumber } from '@/lib/format';
import { toScalePct } from '@/lib/scale';
import { formatState, toDisplayNumber } from '@/lib/variables';

import { VARIABLE_NOTES } from '../content';
import { pointsInWindow, windowStats } from '../dayChart';
import { VariableChart } from './VariableChart';

/**
 * Carta grande de «Qué mide»: la variable en el nodo elegido, con su dato actual y para qué
 * sirve; el mínimo, el promedio y el máximo del periodo (un día o, para el pH, un mes); la
 * gráfica de ese periodo y dónde cayó dentro del rango que admite el contrato del sensor.
 *
 * @param {{
 *   variable: typeof import('@/lib/variables').SOIL_PH,
 *   value?: number | boolean,
 *   nodes: { nodeId: string, name: string, online: boolean }[],
 *   nodeId?: string,
 *   onNodeChange: (nodeId: string) => void,
 *   history?: ReturnType<typeof import('../demo').useDemoVariableHistory>[string],
 * }} props `value` es la lectura más reciente del nodo `nodeId`. La luz llega como estado
 *   (booleano) y su historia como fracción de horas con luz, que se muestra en %.
 */
export function VariableStage({ variable, value, nodes, nodeId, onNodeChange, history }) {
  const format = (number) => formatNumber(number, variable.decimals);
  const node = nodes.find((item) => item.nodeId === nodeId);
  const own = history?.nodes.find((item) => item.nodeId === nodeId);
  const ownPoints = own?.points.map((point) => ({
    ...point,
    avg: toDisplayNumber(variable, point.avg),
  }));
  const points = history && own ? pointsInWindow(ownPoints, history.from, history.to) : [];
  const state = formatState(variable, value);
  const current = toDisplayNumber(variable, value);
  const stats = windowStats(points);
  const [rangeMin, rangeMax] = variable.range;
  const windowLabel = variable.manual ? 'Último mes' : 'Últimas 24 h';
  const summary = stats && [
    { key: 'min', label: 'Mínimo', value: stats.min },
    { key: 'avg', label: 'Promedio', value: stats.avg },
    { key: 'max', label: 'Máximo', value: stats.max },
  ];

  return (
    <article className={`variable-stage variable-stage--${variable.tone}`}>
      <header className="variable-stage__head">
        <span className="variable-stage__icon">
          <Icon name={variable.icon} size={28} />
        </span>
        <div>
          <span className="variable-stage__source">
            {variable.manual ? 'Registro manual' : 'Sensor del nodo'}
          </span>
          <h3>{variable.label}</h3>
        </div>
        {nodes.length > 1 && (
          <div className="variable-stage__nodes">
            <SegmentedControl
              label="Nodo de la simulación"
              value={nodeId}
              onChange={onNodeChange}
              options={nodes.map((item) => ({
                value: item.nodeId,
                label: item.name,
                icon: item.online ? 'sprout' : 'wifiOff',
              }))}
            />
          </div>
        )}
      </header>

      <div className="variable-stage__summary">
        <div className="variable-stage__now">
          {state ? (
            <span className="variable-stage__value">{state}</span>
          ) : typeof value === 'number' ? (
            <>
              <AnimatedNumber
                className="variable-stage__value tabular"
                value={value}
                format={format}
              />
              <span className="variable-stage__unit">{variable.unit}</span>
            </>
          ) : (
            <span className="variable-stage__value">—</span>
          )}
          <small>
            {variable.manual ? `Último registro · ${node?.name}` : `${node?.name} · ahora`}
          </small>
          <p className="variable-stage__note">{VARIABLE_NOTES[variable.key]}</p>
        </div>

        {summary && (
          <div className="variable-stats">
            <span className="variable-stats__window">{windowLabel}</span>
            <dl>
              {summary.map((item) => (
                <div key={item.key} className="variable-stats__item">
                  <dt>{item.label}</dt>
                  <dd className="tabular">
                    {format(item.value)} <small>{variable.unit}</small>
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        )}
      </div>

      {history && (
        <VariableChart
          tone={variable.tone}
          unit={variable.unit}
          decimals={variable.decimals}
          from={history.from}
          to={history.to}
          points={points}
          stats={stats}
          manual={variable.manual}
          baseline={Math.max(rangeMin, 0)}
          nodeName={node?.name ?? ''}
        />
      )}

      {stats && (
        <div className="variable-range">
          <span className="variable-range__track" aria-hidden="true">
            <i
              style={{
                left: `${toScalePct(stats.min, variable.range)}%`,
                width: `${Math.max(1, toScalePct(stats.max, variable.range) - toScalePct(stats.min, variable.range))}%`,
              }}
            />
            {current !== null && <b style={{ left: `${toScalePct(current, variable.range)}%` }} />}
          </span>
          <span className="variable-range__ends tabular">
            <span aria-hidden="true">{formatNumber(rangeMin)}</span>
            <span>
              Lo que midió en el periodo, dentro del rango del sensor ({formatNumber(rangeMin)} a{' '}
              {formatNumber(rangeMax)} {variable.unit})
            </span>
            <span aria-hidden="true">{formatNumber(rangeMax)}</span>
          </span>
        </div>
      )}
    </article>
  );
}
