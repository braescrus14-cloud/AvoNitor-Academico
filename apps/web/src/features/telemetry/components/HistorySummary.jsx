import { formatNumber } from '@/lib/format';
import { toDisplayNumber } from '@/lib/variables';

const SUMMARY_ITEMS = [
  { key: 'avg', label: 'Promedio' },
  { key: 'min', label: 'Mínimo' },
  { key: 'max', label: 'Máximo' },
];

/**
 * Promedio, mínimo y máximo del periodo en cifras grandes, antes de la gráfica. Los valores
 * llegan calculados por la API (`summary`); los de la luz, como % del tiempo con luz.
 *
 * @param {{
 *   summary: { avg: number | null, min: number | null, max: number | null },
 *   variable: { unit: string, decimals: number, tone: string },
 * }} props
 */
export function HistorySummary({ summary, variable }) {
  return (
    <dl className="history-summary" style={{ '--summary-color': `var(--var-${variable.tone})` }}>
      {SUMMARY_ITEMS.map((item) => (
        <div key={item.key}>
          <dt>{item.label}</dt>
          <dd className="tabular">
            {formatNumber(toDisplayNumber(variable, summary[item.key]), variable.decimals) ?? '—'}
            <small>{variable.unit}</small>
          </dd>
        </div>
      ))}
    </dl>
  );
}
