import { motion } from 'motion/react';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Icon } from '@/components/ui/Icon';
import { SignalBars } from '@/components/ui/SignalBars';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { hasCoordinates } from '@/lib/farmLayout';
import { formatDateTime, formatNumber } from '@/lib/format';

import { MapLink } from './MapLink';

/**
 * Sensores de humedad del suelo por separado (`sensors`). Solo los manda un nodo con más de
 * uno (telemetry.v1 del simulador); el nodo real tiene un YL-100 y manda `soil_moisture_pct`.
 */
const SOIL_SENSORS = [
  { key: 'soil_moisture_1_pct', label: 'Sensor 1' },
  { key: 'soil_moisture_2_pct', label: 'Sensor 2' },
];
const formatSoil = (value) => formatNumber(value, 1);

/** Humedad con su unidad, o «Sin dato» (nunca «— %», que se lee como una cifra). */
function SoilValue({ value }) {
  if (typeof value !== 'number') return 'Sin dato';
  return (
    <>
      <AnimatedNumber value={value} format={formatSoil} /> %
    </>
  );
}

/**
 * Ficha técnica de un nodo: conexión, ubicación, señal, sensores de suelo y firmware, todo
 * en vivo. Se resalta cuando el nodo está seleccionado en el croquis. `children` son las
 * acciones del nodo y van al pie, junto al enlace del mapa, para que se vea de qué nodo son.
 *
 * @param {{
 *   device: object,
 *   selected: boolean,
 *   onSelect: () => void,
 *   children?: import('react').ReactNode,
 * }} props `device` es un elemento de `GET /devices`.
 */
export function NodeDetailCard({ device, selected, onSelect, children }) {
  const reading = device.latest_reading;
  const sensors = SOIL_SENSORS.filter(
    (sensor) => typeof reading?.sensors?.[sensor.key] === 'number',
  );

  return (
    <motion.article
      layout
      className={selected ? 'node-detail is-selected' : 'node-detail'}
      onClick={onSelect}
      animate={{ scale: selected ? 1.01 : 1 }}
      transition={{ type: 'spring', stiffness: 400, damping: 30 }}
    >
      <header className="node-detail__header">
        <span className={`node-detail__chip ${device.online ? 'is-online' : ''}`}>
          <Icon name="chip" size={22} />
        </span>
        <div>
          <h2 className="card__title">{device.name}</h2>
          <p className="muted">{device.lot}</p>
        </div>
        {device.online ? (
          <StatusBadge tone="ok" pulse>
            En línea
          </StatusBadge>
        ) : (
          <StatusBadge tone="off" icon="wifiOff">
            Desconectado
          </StatusBadge>
        )}
      </header>

      <dl className="details">
        <div>
          <dt>{device.online ? 'Última conexión' : 'Desconectado desde'}</dt>
          <dd>
            {device.online ? (
              <TimeAgo value={device.last_seen_at} />
            ) : (
              formatDateTime(device.last_seen_at)
            )}
          </dd>
        </div>
        <div>
          <dt>Señal Wi-Fi</dt>
          <dd>
            <SignalBars rssi={device.rssi_dbm} muted={!device.online} />
          </dd>
        </div>
        <div>
          <dt>Humedad del suelo</dt>
          <dd>
            <SoilValue value={reading?.soil_moisture_pct} />
          </dd>
        </div>
        {sensors.map((sensor) => (
          <div key={sensor.key}>
            <dt>Suelo · {sensor.label}</dt>
            <dd>
              <SoilValue value={reading.sensors[sensor.key]} />
            </dd>
          </div>
        ))}
        <div>
          <dt>Firmware</dt>
          <dd>{device.firmware_version ?? 'Sin dato'}</dd>
        </div>
      </dl>
      <footer className="node-detail__footer">
        {hasCoordinates(device) ? (
          <MapLink latitude={device.latitude} longitude={device.longitude} />
        ) : (
          <p className="muted">Sin ubicación registrada.</p>
        )}
        {children && <div className="node-detail__actions">{children}</div>}
      </footer>
    </motion.article>
  );
}
