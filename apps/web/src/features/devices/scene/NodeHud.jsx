import { useEffect } from 'react';

import { Icon } from '@/components/ui/Icon';
import { useRecentReadings } from '@/hooks/useRecentReadings';
import { formatDateTime, formatNumber, formatTime } from '@/lib/format';

/** Lecturas que se ven correr en el registro de la vista del nodo. */
const FEED_READINGS = 6;

/**
 * «Vista del nodo»: la cámara baja a la altura de los árboles y encima se muestra lo que el
 * nodo está enviando, como el visor de un equipo de campo: lecturas de cada sensor, señal,
 * número de secuencia y las últimas lecturas que llegaron. En reproducción muestra los
 * valores de ese instante. Esc o el botón cierran la vista.
 *
 * @param {{
 *   device: object,
 *   snapshot?: { soil: number | null, temp: number | null, humidity: number | null, online: boolean },
 *   live: boolean,
 *   at: number,
 *   onClose: () => void,
 * }} props `device` es el nodo de `/devices`.
 */
export function NodeHud({ device, snapshot, live, at, onClose }) {
  const recent = useRecentReadings(live ? device.node_id : undefined, { limit: FEED_READINGS });
  const readings = recent.data?.readings ?? [];
  const last = readings.at(-1);
  const sensors = device.latest_reading?.sensors ?? {};

  useEffect(() => {
    const onKey = (event) => event.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const value = (number, decimals, unit) =>
    typeof number === 'number' ? `${formatNumber(number, decimals)} ${unit}` : 'Sin dato';

  return (
    <section className="node-hud" aria-label={`Vista del ${device.name}`}>
      <span className="node-hud__corner node-hud__corner--tl" aria-hidden="true" />
      <span className="node-hud__corner node-hud__corner--tr" aria-hidden="true" />
      <span className="node-hud__corner node-hud__corner--bl" aria-hidden="true" />
      <span className="node-hud__corner node-hud__corner--br" aria-hidden="true" />
      <span className="node-hud__cross" aria-hidden="true" />

      <header className="node-hud__top">
        <p>
          <span className={live && snapshot?.online ? 'node-hud__rec is-live' : 'node-hud__rec'} />
          {live ? (snapshot?.online ? 'EN VIVO' : 'SIN CONEXIÓN') : 'REPRODUCCIÓN'} ·{' '}
          {device.name.toUpperCase()} · {device.lot?.toUpperCase()}
        </p>
        <p className="tabular">{formatDateTime(new Date(at).toISOString())}</p>
      </header>

      <dl className="node-hud__readings">
        <div>
          <dt>Suelo</dt>
          <dd>{value(snapshot?.soil, 1, '%')}</dd>
          {live && (
            <span>
              S1 {value(sensors.soil_moisture_1_pct, 1, '%')} · S2{' '}
              {value(sensors.soil_moisture_2_pct, 1, '%')}
            </span>
          )}
        </div>
        <div>
          <dt>Aire</dt>
          <dd>{value(snapshot?.temp, 1, '°C')}</dd>
          <span>{value(snapshot?.humidity, 0, '% HR')}</span>
        </div>
        <div>
          <dt>Enlace</dt>
          <dd>{value(device.rssi_dbm, 0, 'dBm')}</dd>
          <span>Firmware {device.firmware_version}</span>
        </div>
      </dl>

      {live && readings.length > 0 && (
        <ol className="node-hud__feed" aria-label="Últimas lecturas recibidas">
          {[...readings].reverse().map((reading) => (
            <li key={reading.seq} className="tabular">
              #{reading.seq} · {formatTime(reading.ts)} · suelo{' '}
              {formatNumber(reading.soil_moisture_pct, 1)} % ·{' '}
              {formatNumber(reading.air_temperature_c, 1)} °C
            </li>
          ))}
        </ol>
      )}

      <footer className="node-hud__bottom">
        <span className="tabular">
          {last ? `SEQ ${last.seq}` : 'SEQ —'} · {device.latitude.toFixed(4)},{' '}
          {device.longitude.toFixed(4)}
        </span>
        <button type="button" className="node-hud__close" onClick={onClose}>
          <Icon name="close" size={16} /> Salir de la vista
        </button>
      </footer>
    </section>
  );
}
