import { useConsole } from '@/hooks/useConsole';
import { formatDateTime, formatTime } from '@/lib/format';

import { Icon } from './Icon';

/**
 * Registro de eventos al lado de la línea de tiempo (alertas, riegos, análisis). Resalta el
 * último evento antes del instante que se mira; tocar uno lleva la línea de tiempo a ese
 * momento y enfoca su nodo en el mapa.
 *
 * @param {{
 *   title: string,
 *   events: import('@/lib/activity').ActivityEvent[],
 *   emptyMessage?: string,
 *   action?: import('react').ReactNode,
 * }} props `events` en cualquier orden; se muestran del más reciente al más antiguo.
 */
export function EventLog({ title, events, emptyMessage = 'Sin eventos en esta ventana.', action }) {
  const { timeline, seek, selectNode } = useConsole();
  const sorted = [...events].sort((a, b) => Date.parse(b.at) - Date.parse(a.at));
  const visible = sorted.filter((event) => Date.parse(event.at) <= timeline.at);
  const currentKey = visible[0]?.key;
  const today = new Date().toDateString();

  return (
    <section className="event-log" aria-label={title}>
      <header className="event-log__head">
        <h3>{title}</h3>
        <span className="count-pill tabular">{visible.length}</span>
        {action}
      </header>
      {sorted.length === 0 ? (
        <p className="muted event-log__empty">{emptyMessage}</p>
      ) : (
        <ol className="event-log__list">
          {sorted.map((event) => {
            const at = Date.parse(event.at);
            const future = at > timeline.at;
            return (
              <li key={event.key}>
                <button
                  type="button"
                  className={[
                    'event-log__item',
                    `event-log__item--${event.tone}`,
                    event.key === currentKey && 'is-current',
                    future && 'is-future',
                  ]
                    .filter(Boolean)
                    .join(' ')}
                  onClick={() => {
                    seek(at);
                    if (event.nodeId) selectNode(event.nodeId);
                  }}
                >
                  <span className="event-log__icon">
                    <Icon name={event.icon} size={14} />
                  </span>
                  {/* La hora va con el detalle: el título usa todo el ancho de la fila. */}
                  <span className="event-log__text">
                    <strong title={event.title}>{event.title}</strong>
                    <span className="event-log__meta">
                      <span>{event.detail}</span>
                      <time className="tabular" dateTime={event.at}>
                        {new Date(at).toDateString() === today
                          ? formatTime(event.at)
                          : formatDateTime(event.at)}
                      </time>
                    </span>
                  </span>
                </button>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
