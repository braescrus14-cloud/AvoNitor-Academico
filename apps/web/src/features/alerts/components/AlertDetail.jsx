import { Link } from 'react-router';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { ALERT_STATUS_DISPLAY, kindDisplay, severityDisplay } from '@/lib/alerts';
import { formatDateTime } from '@/lib/format';
import { nodeDetailLink } from '@/app/routes';

import { AlertFeedback } from './AlertFeedback';

/**
 * Detalle de una alerta: qué pasó, en qué nodo, su recorrido (llegó, vista, resuelta) y las
 * acciones que le quedan. La hora de «vista» es la del último cambio (`updated_at`), la única
 * que guarda la API mientras la alerta no se resuelve.
 *
 * @param {{
 *   alert: object,
 *   isUpdating: boolean,
 *   onChangeStatus: (status: 'seen' | 'resolved') => void,
 *   isAnswering?: boolean,
 *   onAnswer?: (correct: boolean) => void,
 * }} props `alert` es un elemento de `GET /alerts`. Las alertas del modelo (`anomaly`) suman
 *   en qué se basaron y la pregunta «¿Acertó este aviso?».
 */
export function AlertDetail({ alert, isUpdating, onChangeStatus, isAnswering = false, onAnswer }) {
  const severity = severityDisplay(alert.severity);
  const status = ALERT_STATUS_DISPLAY[alert.status];
  const kind = kindDisplay(alert.kind);
  const resolved = alert.status === 'resolved';
  const steps = [
    { key: 'new', label: 'Llegó', at: alert.created_at, done: true },
    {
      key: 'seen',
      label: 'Vista',
      at: alert.status === 'seen' ? alert.updated_at : null,
      done: alert.status !== 'new',
    },
    { key: 'resolved', label: 'Resuelta', at: alert.resolved_at, done: resolved },
  ];
  return (
    <article className={`alert-detail alert-detail--${resolved ? 'resolved' : severity.tone}`}>
      <div className="row">
        <StatusBadge tone={resolved ? 'off' : severity.tone} icon={severity.icon}>
          {severity.label}
        </StatusBadge>
        <StatusBadge tone={status.tone} pulse={alert.status === 'new'}>
          {status.label}
        </StatusBadge>
      </div>
      <h2 className="alert-detail__title">{alert.title}</h2>
      <p>{alert.description}</p>

      <KeyValueList
        items={[
          {
            label: 'Nodo',
            value: alert.node_id ? (
              <Link {...nodeDetailLink(alert.node_id)}>{alert.node_id}</Link>
            ) : (
              'Toda la finca'
            ),
          },
          {
            label: 'Tipo',
            value: (
              <>
                <Icon name={kind.icon} size={14} /> {kind.label}
              </>
            ),
          },
          { label: 'Llegó', value: formatDateTime(alert.created_at) },
        ]}
      />

      {alert.kind === 'anomaly' && onAnswer && (
        <AlertFeedback alert={alert} isSaving={isAnswering} onAnswer={onAnswer} />
      )}

      <ol className="alert-steps" aria-label="Recorrido de la alerta">
        {steps.map((step) => (
          <li key={step.key} className={step.done ? 'is-done' : undefined}>
            <span className="alert-steps__dot" aria-hidden="true">
              {step.done && <Icon name="check" size={12} />}
            </span>
            <span>
              {step.label}
              <span className="muted alert-steps__at">
                {step.done ? (step.at ? formatDateTime(step.at) : 'Sí') : 'Pendiente'}
              </span>
            </span>
          </li>
        ))}
      </ol>

      {!resolved && (
        <div className="alert-detail__actions">
          {alert.status === 'new' && (
            <Button
              variant="secondary"
              icon="eye"
              disabled={isUpdating}
              onClick={() => onChangeStatus('seen')}
            >
              Marcar vista
            </Button>
          )}
          <Button icon="check" disabled={isUpdating} onClick={() => onChangeStatus('resolved')}>
            Resolver
          </Button>
        </div>
      )}
    </article>
  );
}
