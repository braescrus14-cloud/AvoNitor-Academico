import { Link } from 'react-router';

import { Icon } from '@/components/ui/Icon';
import { SignalBars } from '@/components/ui/SignalBars';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { kitStateOf } from '@/lib/nodeKit';
import { SENSOR_VARIABLES, formatVariableValue } from '@/lib/variables';
import { nodeDetailLink } from '@/app/routes';

import { NodeKitFigure } from '../kit/NodeKitFigure';
import { NODE_STATUS_DISPLAY } from '../nodeStatus';

/**
 * Tarjeta de un nodo en la planilla de Nodos: su kit dibujado con el estado en vivo, el
 * estado de conexión, las cuatro variables, la señal, el último dato, si está regando y sus
 * alertas. `children` son las acciones del nodo.
 *
 * @param {{
 *   device: object,
 *   alertCount?: number,
 *   children?: import('react').ReactNode,
 * }} props `device` es un elemento de `GET /devices`.
 */
export function NodeSheetCard({ device, alertCount = 0, children }) {
  const state = kitStateOf(device);
  const status = NODE_STATUS_DISPLAY[state.status];
  const reading = device.latest_reading ?? {};
  const soil = formatVariableValue(SENSOR_VARIABLES[0], reading.soil_moisture_pct);

  return (
    <article className={`node-sheet node-sheet--${state.status}`}>
      <header className="node-sheet__head">
        <div>
          <h3 className="node-sheet__name">
            <Link {...nodeDetailLink(device.node_id)}>{device.name}</Link>
          </h3>
          <p className="muted">
            {device.lot}
            {device.name !== device.node_id && ` · ${device.node_id}`}
          </p>
        </div>
        <StatusBadge tone={status.tone} icon={status.icon} pulse={state.status === 'online'}>
          {status.label}
        </StatusBadge>
      </header>

      <NodeKitFigure
        state={state}
        className="node-sheet__figure"
        label={`Kit de ${device.name}: ${status.label.toLowerCase()}, suelo ${soil ?? 'sin dato'}${state.irrigating ? ', regando' : ''}.`}
      />

      <div className="node-sheet__data">
        <dl className="node-sheet__vars">
          {SENSOR_VARIABLES.map((variable) => (
            <div key={variable.key} className={`node-sheet__var node-sheet__var--${variable.tone}`}>
              <dt>
                <Icon name={variable.icon} size={14} /> {variable.shortLabel}
              </dt>
              <dd className="tabular">
                {formatVariableValue(variable, reading[variable.key], { short: true }) ??
                  'Sin dato'}
              </dd>
            </div>
          ))}
        </dl>

        <ul className="node-sheet__facts">
          <li>
            <Icon name="clock" size={14} />
            {device.last_seen_at ? (
              <span>
                Último dato <TimeAgo value={device.last_seen_at} />
              </span>
            ) : (
              <span>Nunca ha enviado datos</span>
            )}
          </li>
          <li>
            <span>Señal</span>
            <SignalBars rssi={device.rssi_dbm} muted={state.status !== 'online'} />
          </li>
          <li className={state.irrigating ? 'is-active' : undefined}>
            <Icon name={state.irrigating ? 'drop' : 'dropOff'} size={14} />
            {state.irrigating ? 'Regando ahora' : 'Válvula cerrada'}
          </li>
          <li className={alertCount > 0 ? 'is-alert' : undefined}>
            <Icon name={alertCount > 0 ? 'alert' : 'checkCircle'} size={14} />
            {alertCount === 0
              ? 'Sin alertas'
              : `${alertCount} ${alertCount === 1 ? 'alerta activa' : 'alertas activas'}`}
          </li>
        </ul>

        {children && <footer className="node-sheet__actions">{children}</footer>}
      </div>
    </article>
  );
}
