import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatNumber } from '@/lib/format';

import { PhScale } from './PhScale';

/**
 * El pH de un nodo: el último registro en grande, sobre la escala de 0 a 14, cuándo se tomó,
 * quién lo anotó y cuánto cambió desde el anterior. Sin registros, lo dice.
 *
 * @param {{
 *   name: string,
 *   summary?: { latest: object, previous: object | null, count: number },
 * }} props `summary` es la entrada del nodo en `phByNode`.
 */
export function PhNodeCard({ name, summary }) {
  if (!summary) {
    return (
      <article className="ph-node is-empty">
        <strong>{name}</strong>
        <p className="muted">Sin registros de pH todavía.</p>
      </article>
    );
  }
  const { latest, previous, count } = summary;
  const change = previous ? latest.value - previous.value : null;
  return (
    <article className="ph-node">
      <header className="row">
        <strong>{name}</strong>
        <span className="muted">{count === 1 ? '1 registro' : `${count} registros`}</span>
      </header>
      <p className="ph-node__value tabular">
        {formatNumber(latest.value, 1)}
        {change !== null && (
          <span className="muted ph-node__change">
            {change === 0
              ? 'igual que el anterior'
              : `${change > 0 ? '+' : '−'}${formatNumber(Math.abs(change), 1)} desde el anterior`}
          </span>
        )}
      </p>
      <PhScale value={latest.value} />
      <p className="muted ph-node__meta">
        <TimeAgo value={latest.measured_at} />
        {latest.created_by && ` · ${latest.created_by}`}
      </p>
    </article>
  );
}
