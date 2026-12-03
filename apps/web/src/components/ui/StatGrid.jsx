/**
 * Cifras grandes del detalle de un elemento (p. ej. humedad, temperatura y señal de un
 * nodo), con unidad y una línea de apoyo debajo.
 *
 * @param {{
 *   items: { label: string, value: import('react').ReactNode, unit?: string, note?: string, tone?: string }[],
 * }} props `tone` colorea la cifra con --var-<tone> (siempre va junto al nombre).
 */
export function StatGrid({ items }) {
  return (
    <dl className="stat-grid">
      {items.map((item) => (
        <div
          key={item.label}
          style={item.tone ? { '--stat': `var(--var-${item.tone})` } : undefined}
        >
          <dt>{item.label}</dt>
          <dd>
            <strong className="tabular">{item.value ?? '—'}</strong>
            {item.unit && <small>{item.unit}</small>}
          </dd>
          {item.note && <span className="stat-grid__note">{item.note}</span>}
        </div>
      ))}
    </dl>
  );
}
