import { Card } from '@/components/ui/Card';
import { formatNumber } from '@/lib/format';
import { toScalePct } from '@/lib/scale';
import { SENSOR_VARIABLES, toDisplayNumber } from '@/lib/variables';

import { sharedScale } from '../ranges';

/**
 * Comparación de los nodos del reporte, una tarjeta por variable: por cada nodo, una barra
 * del mínimo al máximo del periodo con una marca en el promedio, sobre una escala común. Así
 * se ve de un vistazo qué nodo estuvo más seco o más caliente. La luz va en % del tiempo.
 *
 * @param {{ nodes: { node_id: string, name: string, variables?: object }[] }} props `nodes`
 *   del resumen de `GET /reports/{id}`.
 */
export function VariableRanges({ nodes }) {
  return (
    <div className="report-ranges">
      {SENSOR_VARIABLES.map((variable) => {
        const rows = nodes.map((node) => {
          const stats = node.variables?.[variable.key] ?? {};
          return {
            node,
            avg: toDisplayNumber(variable, stats.avg),
            min: toDisplayNumber(variable, stats.min),
            max: toDisplayNumber(variable, stats.max),
          };
        });
        const scale = sharedScale(rows, variable.range);
        const unit = variable.states ? '% del tiempo con luz' : `En ${variable.unit}`;
        return (
          <Card
            key={variable.key}
            eyebrow={unit}
            title={variable.label}
            className="report-range-card"
          >
            <ul className="report-range" style={{ '--range-color': `var(--var-${variable.tone})` }}>
              {rows.map((row) => {
                const from = toScalePct(row.min, scale);
                const to = toScalePct(row.max, scale);
                const mark = toScalePct(row.avg, scale);
                return (
                  <li key={row.node.node_id}>
                    <span className="report-range__name">{row.node.name}</span>
                    {from === null ? (
                      <span className="muted report-range__empty">Sin datos</span>
                    ) : (
                      <>
                        <span className="report-range__track" aria-hidden="true">
                          <span
                            className="report-range__bar"
                            style={{ left: `${from}%`, width: `${Math.max(to - from, 1)}%` }}
                          />
                          {mark !== null && (
                            <span className="report-range__avg" style={{ left: `${mark}%` }} />
                          )}
                        </span>
                        <span className="report-range__values tabular">
                          {formatNumber(row.min, variable.decimals)}–
                          {formatNumber(row.max, variable.decimals)}
                          <span className="muted">
                            {' '}
                            · prom. {formatNumber(row.avg, variable.decimals)}
                          </span>
                        </span>
                      </>
                    )}
                  </li>
                );
              })}
            </ul>
            <p className="report-range__scale muted tabular" aria-hidden="true">
              <span>{formatNumber(scale[0], variable.decimals)}</span>
              <span>{formatNumber(scale[1], variable.decimals)}</span>
            </p>
          </Card>
        );
      })}
    </div>
  );
}
