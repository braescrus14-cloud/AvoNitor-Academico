import { formatNumber } from '@/lib/format';
import { toDisplayNumber } from '@/lib/variables';

import { COMPARE_TONES } from '../compare';

/**
 * Promedio, mínimo y máximo del periodo de cada nodo comparado, en una tabla corta. Los
 * valores llegan calculados por la API (`summary`).
 *
 * @param {{
 *   series: { nodeId: string, summary: { avg: number | null, min: number | null, max: number | null } }[],
 *   variable: { unit: string, decimals: number },
 *   nodeNames: Record<string, string>,
 * }} props
 */
export function CompareSummary({ series, variable, nodeNames }) {
  const show = (value) => formatNumber(toDisplayNumber(variable, value), variable.decimals) ?? '—';
  return (
    <table className="compare-summary">
      <thead>
        <tr>
          <th scope="col">Nodo</th>
          <th scope="col">Promedio</th>
          <th scope="col">Mínimo</th>
          <th scope="col">Máximo</th>
        </tr>
      </thead>
      <tbody>
        {series.map((item, index) => (
          <tr key={item.nodeId}>
            <th scope="row">
              <span
                className="compare-summary__swatch"
                style={{ background: COMPARE_TONES[index % COMPARE_TONES.length] }}
                aria-hidden="true"
              />
              {nodeNames[item.nodeId] ?? item.nodeId}
            </th>
            <td className="tabular">{show(item.summary?.avg)}</td>
            <td className="tabular">{show(item.summary?.min)}</td>
            <td className="tabular">{show(item.summary?.max)}</td>
          </tr>
        ))}
      </tbody>
      <caption className="muted">Valores en {variable.unit}</caption>
    </table>
  );
}
