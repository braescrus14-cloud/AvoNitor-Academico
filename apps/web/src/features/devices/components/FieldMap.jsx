import { motion } from 'motion/react';

import { placeDevices } from '@/lib/farmLayout';

/** Lienzo del croquis en unidades SVG; el margen evita que un nodo quede pegado al borde. */
const VIEW_WIDTH = 320;
const VIEW_HEIGHT = 200;
const MARGIN = 36;
const CROP_ROWS = 9;

/**
 * Convierte coordenadas a posiciones del croquis. Es una proyección plana: a la escala de
 * una finca (cientos de metros) la curvatura de la Tierra no se nota.
 */
function project(points) {
  const lats = points.map((point) => point.latitude);
  const lons = points.map((point) => point.longitude);
  const [minLat, maxLat] = [Math.min(...lats), Math.max(...lats)];
  const [minLon, maxLon] = [Math.min(...lons), Math.max(...lons)];
  const spanLat = maxLat - minLat || 1;
  const spanLon = maxLon - minLon || 1;
  return (point) => ({
    x: MARGIN + ((point.longitude - minLon) / spanLon) * (VIEW_WIDTH - MARGIN * 2),
    y: MARGIN + ((maxLat - point.latitude) / spanLat) * (VIEW_HEIGHT - MARGIN * 2),
  });
}

/**
 * Croquis de la finca con los nodos ubicados según sus coordenadas reales, sobre surcos
 * decorativos. Cada lectura que llega de un nodo sale como una onda desde su punto, y un
 * nodo regando muestra un anillo de agua. Tocar un nodo lo selecciona para resaltar su ficha.
 *
 * @param {{
 *   farm: { latitude: number, longitude: number },
 *   devices: { node_id: string, name: string, latitude: number | null, longitude: number | null, online: boolean, valve_open: boolean, latest_reading: { ts: string } | null }[],
 *   selectedNodeId?: string,
 *   onSelect: (nodeId: string) => void,
 * }} props
 */
export function FieldMap({ farm, devices, selectedNodeId, onSelect }) {
  const placed = placeDevices(farm, devices);
  const toView = project([farm, ...placed]);
  const center = toView(farm);

  return (
    <figure className="field-map">
      <svg viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`} role="group" aria-label="Croquis de nodos">
        {Array.from({ length: CROP_ROWS }, (_, index) => (
          <path
            key={index}
            className="field-map__row"
            d={`M -10 ${20 + index * 22} C 100 ${10 + index * 22}, 220 ${32 + index * 22}, 330 ${18 + index * 22}`}
          />
        ))}
        <g className="field-map__farm" transform={`translate(${center.x} ${center.y})`}>
          <rect x="-7" y="-7" width="14" height="14" rx="3" />
          <text y="22">Finca</text>
        </g>
        {placed.map((device) => {
          const { x, y } = toView(device);
          const selected = device.node_id === selectedNodeId;
          return (
            <g
              key={device.node_id}
              className={`field-map__node ${device.online ? 'is-online' : 'is-offline'} ${selected ? 'is-selected' : ''}`}
              transform={`translate(${x} ${y})`}
              role="button"
              tabIndex={0}
              aria-pressed={selected}
              aria-label={`${device.name}, ${device.online ? 'en línea' : 'desconectado'}${device.valve_open ? ', regando' : ''}`}
              onClick={() => onSelect(device.node_id)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  onSelect(device.node_id);
                }
              }}
            >
              {device.online && <circle className="field-map__pulse" r="10" />}
              {/* La clave es la hora de la lectura: cada dato nuevo dispara otra onda. */}
              {device.online && device.latest_reading && (
                <circle key={device.latest_reading.ts} className="field-map__ping" r="10" />
              )}
              {device.valve_open && <circle className="field-map__water" r="16" />}
              <motion.circle
                className="field-map__dot"
                r="10"
                animate={{ scale: selected ? 1.25 : 1 }}
                transition={{ type: 'spring', stiffness: 400, damping: 20 }}
              />
              <text y="-16">{device.name}</text>
            </g>
          );
        })}
      </svg>
      <figcaption className="muted">
        Croquis aproximado según las coordenadas de cada nodo; los que no tienen se dibujan
        alrededor de la finca. Toque un nodo para ver su ficha.
      </figcaption>
    </figure>
  );
}
