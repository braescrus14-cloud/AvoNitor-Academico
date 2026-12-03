import { Icon } from '@/components/ui/Icon';

/**
 * Resumen de arriba de la bandeja: activas críticas, activas en advertencia, sin ver y
 * resueltas. Cada recuadro filtra la bandeja por lo que cuenta.
 *
 * @param {{
 *   summary: { critical: number, warning: number, unseen: number, resolved: number },
 *   onPick: (view: 'critical' | 'warning' | 'unseen' | 'resolved') => void,
 * }} props
 */
export function AlertSummary({ summary, onPick }) {
  const tiles = [
    { key: 'critical', label: 'Críticas activas', icon: 'critical', tone: 'danger' },
    { key: 'warning', label: 'Advertencias activas', icon: 'alert', tone: 'warning' },
    { key: 'unseen', label: 'Sin ver', icon: 'bellRing', tone: 'info' },
    { key: 'resolved', label: 'Resueltas', icon: 'checkCircle', tone: 'ok' },
  ];
  return (
    <div className="alert-summary">
      {tiles.map((tile) => (
        <button
          key={tile.key}
          type="button"
          className={`alert-summary__tile alert-summary__tile--${tile.tone}`}
          onClick={() => onPick(tile.key)}
        >
          <Icon name={tile.icon} size={18} />
          <strong className="tabular">{summary[tile.key]}</strong>
          <span>{tile.label}</span>
        </button>
      ))}
    </div>
  );
}
