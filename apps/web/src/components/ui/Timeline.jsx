import { useConsole } from '@/hooks/useConsole';
import { formatDateTime } from '@/lib/format';
import {
  PLAYBACK_SPEEDS,
  TIMELINE_RANGES,
  bubbleAnchor,
  positionOf,
  timeTicks,
} from '@/lib/timeline';

import { Icon } from './Icon';

const dayFormat = new Intl.DateTimeFormat('es-CO', { weekday: 'short', day: 'numeric' });
/** Teclas de flecha: un paso es 1/96 de la ventana (15 min en 24 h). */
const KEY_STEPS = 96;

/**
 * Línea de tiempo de la consola, como en una herramienta de análisis forense: reproducir o
 * pausar, velocidad, ventana (24 h o 7 días), marcas de eventos sobre la pista y un cabezal
 * que se arrastra. Todo lo demás de la consola (mapa, gráficas, registros) se mueve al
 * instante elegido. «En vivo» vuelve al presente.
 *
 * @param {{
 *   from: number,
 *   to: number,
 *   events?: { key: string, at: string, kind: string, title: string }[],
 *   onNextEvent?: () => void,
 * }} props
 */
export function Timeline({ from, to, events = [], onNextEvent }) {
  const { timeline, seek, goLive, togglePlay, setSpeed, setRange } = useConsole();
  const at = timeline.at;
  const head = positionOf(at, from, to) * 100;

  function seekFromPointer(event) {
    const box = event.currentTarget.getBoundingClientRect();
    seek(from + ((event.clientX - box.left) / box.width) * (to - from));
  }

  function onKeyDown(event) {
    const stepMs = (to - from) / KEY_STEPS;
    if (event.key === 'ArrowLeft') seek(at - stepMs);
    else if (event.key === 'ArrowRight') seek(at + stepMs);
    else if (event.key === 'End') goLive();
    else if (event.key === 'Home') seek(from);
    else return;
    event.preventDefault();
  }

  return (
    <section className="timeline" aria-label="Línea de tiempo">
      <div className="timeline__controls">
        <button type="button" className="tool-button" onClick={togglePlay}>
          <Icon name={timeline.playing ? 'pause' : 'play'} size={16} />
          {timeline.playing ? 'Pausar' : 'Reproducir'}
        </button>
        {onNextEvent && (
          <button type="button" className="tool-button" onClick={onNextEvent}>
            <Icon name="skipForward" size={16} />
            Siguiente evento
          </button>
        )}
        <label className="tool-select">
          <span className="visually-hidden">Velocidad de reproducción</span>
          <select value={timeline.speed} onChange={(event) => setSpeed(Number(event.target.value))}>
            {PLAYBACK_SPEEDS.map((speed) => (
              <option key={speed.value} value={speed.value}>
                {speed.label}
              </option>
            ))}
          </select>
        </label>
        <label className="tool-select">
          <span className="visually-hidden">Ventana de tiempo</span>
          <select value={timeline.range} onChange={(event) => setRange(event.target.value)}>
            {TIMELINE_RANGES.map((range) => (
              <option key={range.value} value={range.value}>
                {range.label}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          className={timeline.live ? 'live-button is-live' : 'live-button'}
          onClick={goLive}
          aria-pressed={timeline.live}
        >
          <span className="live-button__dot" aria-hidden="true" />
          {timeline.live ? 'En vivo' : 'Volver a en vivo'}
        </button>
      </div>

      <div
        className="timeline__track"
        role="slider"
        tabIndex={0}
        aria-label="Instante que se muestra"
        aria-valuemin={from}
        aria-valuemax={to}
        aria-valuenow={at}
        aria-valuetext={timeline.live ? 'En vivo' : formatDateTime(new Date(at).toISOString())}
        onKeyDown={onKeyDown}
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          seekFromPointer(event);
        }}
        onPointerMove={(event) => event.buttons === 1 && seekFromPointer(event)}
      >
        <span className="timeline__played" style={{ width: `${head}%` }} />
        {events.map((event) => (
          <span
            key={event.key}
            className={`timeline__mark timeline__mark--${event.kind}`}
            style={{ left: `${positionOf(Date.parse(event.at), from, to) * 100}%` }}
            title={event.title}
          />
        ))}
        <span className="timeline__head" style={{ left: `${head}%` }}>
          <span className={`timeline__bubble timeline__bubble--${bubbleAnchor(head)} tabular`}>
            {timeline.live ? 'Ahora' : formatDateTime(new Date(at).toISOString())}
          </span>
        </span>
      </div>

      <div className="timeline__ticks" aria-hidden="true">
        {timeTicks(from, to).map((tick) => (
          <span
            key={tick.at}
            className={tick.major ? 'is-major' : undefined}
            style={{ left: `${positionOf(tick.at, from, to) * 100}%` }}
          >
            {tick.major
              ? dayFormat.format(tick.at)
              : `${String(new Date(tick.at).getHours()).padStart(2, '0')}:00`}
          </span>
        ))}
      </div>
    </section>
  );
}
