import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { ScaleBar } from '@/components/ui/ScaleBar';
import { SignalBars } from '@/components/ui/SignalBars';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { formatNumber } from '@/lib/format';

/** Cómo se muestra cada estado de un sensor o actuador (`status` de `/system/sensors`). */
const STATUS_DISPLAY = {
  ok: { label: 'Funcionando', tone: 'ok', icon: 'check' },
  no_data: { label: 'Sin datos', tone: 'warning', icon: 'alert' },
  offline: { label: 'Sin conexión', tone: 'off', icon: 'wifiOff' },
  planned: { label: 'Por instalar', tone: 'info', icon: 'clock' },
};
const formatCount = (value) => String(Math.round(value));

/**
 * Salud de cada nodo: lecturas de la última hora, pérdida, señal y estado de cada sensor y
 * actuador (`GET /system/sensors`).
 *
 * @param {{ nodes: object[] }} props
 */
export function SensorHealthGrid({ nodes }) {
  return (
    <div className="grid-cards">
      {nodes.map((node, index) => {
        const receivedPct = (node.readings_last_hour / node.expected_readings_per_hour) * 100;
        return (
          <Card
            key={`${node.node_id}-${index}`}
            // Si el nombre es el mismo identificador, no se repite arriba.
            eyebrow={node.name === node.node_id ? undefined : node.node_id}
            title={node.name}
            action={
              node.online ? (
                <StatusBadge tone="ok" pulse>
                  En línea
                </StatusBadge>
              ) : (
                <StatusBadge tone="off" icon="wifiOff">
                  Desconectado
                </StatusBadge>
              )
            }
          >
            <div className="link-quality">
              <div>
                <span className="muted">Lecturas en la última hora</span>
                <strong className="tabular">
                  <AnimatedNumber value={node.readings_last_hour} format={formatCount} />/
                  {node.expected_readings_per_hour}
                </strong>
                <ScaleBar pct={receivedPct} tone={node.online ? 'soil' : 'temp'} />
              </div>
              <div>
                <span className="muted">Pérdida de datos</span>
                {/* Sin lecturas en la hora no hay huecos de `seq` que contar. */}
                <strong className="tabular">
                  {node.packet_loss_pct === null
                    ? 'Sin lecturas'
                    : `${formatNumber(node.packet_loss_pct, 1)} %`}
                </strong>
                <span className="muted">
                  Último dato <TimeAgo value={node.last_seen_at} />
                </span>
                <span className="link-quality__signal">
                  <span className="muted">Señal</span>
                  <SignalBars rssi={node.rssi_dbm} muted={!node.online} />
                </span>
              </div>
            </div>
            <ul className="device-list">
              {[...node.sensors, ...node.actuators].map((item) => {
                const status = STATUS_DISPLAY[item.status];
                return (
                  <li key={item.key}>
                    <span className={`device-list__icon device-list__icon--${status.tone}`}>
                      <Icon
                        name={item.model ? 'chip' : item.key === 'flow' ? 'waves' : 'valve'}
                        size={18}
                      />
                    </span>
                    <span>
                      <strong>{item.label}</strong>
                      <span className="muted">
                        {item.model ?? 'Actuador'}
                        {typeof item.value === 'number' &&
                          ` · ${formatNumber(item.value, 1)} ${item.unit}`}
                      </span>
                    </span>
                    <StatusBadge tone={status.tone} icon={status.icon}>
                      {status.label}
                    </StatusBadge>
                  </li>
                );
              })}
            </ul>
          </Card>
        );
      })}
    </div>
  );
}
