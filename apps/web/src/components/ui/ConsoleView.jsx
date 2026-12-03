import { useConsole } from '@/hooks/useConsole';

import { TimeChart } from './TimeChart';
import { Timeline } from './Timeline';

/** Al saltar al siguiente evento se ignoran los que están a menos de esto del instante actual. */
const NEXT_EVENT_MARGIN_MS = 1000;

/**
 * Lo que cada pestaña de la consola pone alrededor del mapa: el panel lateral (inspector)
 * y, abajo, la línea de tiempo con sus gráficas sincronizadas y el registro de eventos. Todas
 * las gráficas muestran la misma ventana y el mismo instante que el mapa.
 *
 * @param {{
 *   label: string,
 *   inspector: import('react').ReactNode,
 *   timeline: { from: number, to: number, events: import('@/lib/activity').ActivityEvent[] },
 *   charts?: {
 *     key: string, title: string, unit: string, decimals?: number,
 *     series: { key: string, label: string, tone: string, points: { ts: string, avg: number }[] }[],
 *     floor?: [number, number], step?: boolean,
 *   }[],
 *   log?: import('react').ReactNode,
 * }} props `label` nombra el panel lateral para lectores de pantalla (p. ej. «Riego»).
 */
export function ConsoleView({ label, inspector, timeline, charts = [], log }) {
  const { timeline: state, seek, goLive, selectNode } = useConsole();
  const { from, to, events } = timeline;

  function nextEvent() {
    const upcoming = events
      .filter((event) => Date.parse(event.at) > state.at + NEXT_EVENT_MARGIN_MS)
      .sort((a, b) => Date.parse(a.at) - Date.parse(b.at))[0];
    if (!upcoming) {
      goLive();
      return;
    }
    seek(Date.parse(upcoming.at));
    if (upcoming.nodeId) selectNode(upcoming.nodeId);
  }

  return (
    <>
      <aside className="console__inspector" aria-label={label}>
        {inspector}
      </aside>
      <section className="console__dock" aria-label="Línea de tiempo y gráficas">
        <Timeline from={from} to={to} events={events} onNextEvent={nextEvent} />
        <div className={log ? 'dock__body' : 'dock__body dock__body--charts'}>
          {charts.length > 0 && (
            <div className="dock__charts">
              {charts.map(({ key, ...chart }) => (
                <TimeChart key={key} {...chart} from={from} to={to} at={state.at} onSeek={seek} />
              ))}
            </div>
          )}
          {log}
        </div>
      </section>
    </>
  );
}
