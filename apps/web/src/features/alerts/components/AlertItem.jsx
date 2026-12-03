import { Icon } from '@/components/ui/Icon';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { useNow } from '@/hooks/useNow';
import { ALERT_STATUS_DISPLAY, kindDisplay, severityDisplay } from '@/lib/alerts';

/** Una alerta de hace menos de dos minutos se marca como recién llegada. */
const FRESH_ALERT_MS = 2 * 60_000;

/**
 * Una fila de la bandeja de alertas: severidad (color, ícono y palabra), título, nodo, tipo,
 * hace cuánto llegó y si sigue sin ver. Es un botón que abre su detalle.
 *
 * @param {{
 *   alert: { id: string, severity: string, status: string, kind: string, node_id: string, title: string, created_at: string },
 *   selected: boolean,
 *   onSelect: () => void,
 * }} props
 */
export function AlertItem({ alert, selected, onSelect }) {
  const severity = severityDisplay(alert.severity);
  const kind = kindDisplay(alert.kind);
  const resolved = alert.status === 'resolved';
  const now = useNow();
  const fresh = alert.status === 'new' && now - Date.parse(alert.created_at) < FRESH_ALERT_MS;
  return (
    <button
      type="button"
      className={`alert-row alert-row--${resolved ? 'resolved' : severity.tone}${selected ? ' is-selected' : ''}`}
      aria-pressed={selected}
      onClick={onSelect}
    >
      <span className="alert-row__icon" aria-hidden="true">
        <Icon name={severity.icon} size={18} />
      </span>
      <span className="alert-row__main">
        <span className="alert-row__title">
          {alert.status === 'new' && <span className="alert-row__unseen" aria-hidden="true" />}
          {alert.title}
        </span>
        <span className="alert-row__meta">
          <span>{severity.label}</span>
          <span>
            <Icon name={kind.icon} size={12} /> {kind.label}
          </span>
          {alert.node_id && <span>{alert.node_id}</span>}
          <span className="visually-hidden">{ALERT_STATUS_DISPLAY[alert.status]?.label}</span>
        </span>
      </span>
      <span className="alert-row__time">
        {fresh ? <strong>Recién llegada</strong> : <TimeAgo value={alert.created_at} />}
      </span>
    </button>
  );
}
