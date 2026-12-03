import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { SignalBars } from '@/components/ui/SignalBars';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { hasCoordinates } from '@/lib/farmLayout';
import { formatDateTime, formatNumber } from '@/lib/format';
import { getVariable, formatVariableValue } from '@/lib/variables';

import { NODE_PARTS } from '../kit/nodeParts';
import { MapLink } from './MapLink';

const value = (key, reading, options) =>
  formatVariableValue(getVariable(key), reading?.[key], options) ?? 'Sin dato';

/** Qué se muestra de cada pieza: su sensor o actuador, con lo que dice `GET /devices`. */
const PART_CONTENT = {
  node: (device) => ({
    hint: 'La caja con el ESP32: se conecta por Wi-Fi y manda una lectura cada pocos segundos.',
    items: [
      { label: 'Identificador', value: device.node_id },
      {
        label: device.online ? 'Último dato' : 'Sin conexión desde',
        value: device.last_seen_at ? (
          device.online ? (
            <TimeAgo value={device.last_seen_at} />
          ) : (
            formatDateTime(device.last_seen_at)
          )
        ) : (
          'Nunca ha enviado datos'
        ),
      },
      { label: 'Señal Wi-Fi', value: <SignalBars rssi={device.rssi_dbm} muted={!device.online} /> },
      { label: 'Firmware', value: device.firmware_version ?? 'Sin dato' },
    ],
    footer: hasCoordinates(device) ? (
      <MapLink latitude={device.latitude} longitude={device.longitude} />
    ) : (
      <p className="muted">Sin ubicación registrada.</p>
    ),
  }),
  soil: (device) => ({
    hint: 'La sonda capacitiva enterrada junto al árbol. El agua en los vidrios del dibujo llega hasta esta humedad.',
    items: [
      { label: 'Humedad del suelo', value: value('soil_moisture_pct', device.latest_reading) },
      ...['soil_moisture_1_pct', 'soil_moisture_2_pct']
        .filter((key) => typeof device.latest_reading?.sensors?.[key] === 'number')
        .map((key, index) => ({
          label: `Sonda ${index + 1}`,
          value: `${formatNumber(device.latest_reading.sensors[key], 1)} %`,
        })),
    ],
  }),
  air: (device) => ({
    hint: 'El DHT22 dentro del abrigo de platos, a la sombra: mide el aire sin que el sol lo caliente.',
    items: [
      { label: 'Temperatura del aire', value: value('air_temperature_c', device.latest_reading) },
      { label: 'Humedad del aire', value: value('air_humidity_pct', device.latest_reading) },
    ],
  }),
  light: (device) => ({
    hint: 'El módulo LDR bajo la cúpula: dice si hay luz o no, sin medir cuánta.',
    items: [{ label: 'Luz', value: value('light_detected', device.latest_reading) }],
  }),
  valve: (device) => ({
    hint: 'La electroválvula que abre el riego por goteo. El relé del nodo la acciona y la cierra al cumplir el tiempo o si se pierde la conexión.',
    items: [{ label: 'Válvula', value: device.valve_open ? 'Abierta: regando' : 'Cerrada' }],
    footer: (
      <Link to="/riego" className="link-action">
        Ir a Riego <Icon name="arrowRight" size={14} />
      </Link>
    ),
  }),
};

/**
 * Detalle de la pieza elegida en la ficha del nodo.
 *
 * @param {{ device: object, part: string }} props `device` es un elemento de `GET /devices`.
 */
export function NodePartPanel({ device, part }) {
  const meta = NODE_PARTS.find((item) => item.key === part) ?? NODE_PARTS[0];
  const content = PART_CONTENT[meta.key](device);
  return (
    <section className="node-part" aria-live="polite" aria-labelledby="node-part-title">
      <h2 id="node-part-title" className="node-part__title">
        <Icon name={meta.icon} size={18} /> {meta.label}
      </h2>
      <p className="muted">{content.hint}</p>
      <KeyValueList items={content.items} />
      {content.footer}
    </section>
  );
}
