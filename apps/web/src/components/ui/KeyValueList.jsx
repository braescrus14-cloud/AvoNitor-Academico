/**
 * Ficha de datos en dos columnas (nombre y valor), como el resumen de un incidente.
 *
 * @param {{ items: { label: string, value: import('react').ReactNode }[] }} props
 */
export function KeyValueList({ items }) {
  return (
    <dl className="kv-list">
      {items.map((item) => (
        <div key={item.label}>
          <dt>{item.label}</dt>
          <dd>{item.value ?? '—'}</dd>
        </div>
      ))}
    </dl>
  );
}
