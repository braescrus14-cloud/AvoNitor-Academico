import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { formatDuration, formatNumber, formatTime } from '@/lib/format';
import { ORIGIN_LABELS } from '@/lib/irrigation';

import { ValveDial } from './ValveDial';

const formatLiters = (value) => formatNumber(value, 1);

/**
 * Válvula del nodo: lo primero que se ve y donde se actúa. Abierta muestra el dial con el
 * tiempo restante, quién la abrió, cuándo se cierra sola, los litros que van (caudalímetro de
 * ejemplo) y el botón para apagarla ya. Cerrada no ocupa espacio con un dial quieto: muestra
 * directamente `children`, el encendido manual. `ends_at` y `water_volume_l` los calcula el
 * core; aquí solo se muestran.
 *
 * @param {{
 *   status: { online: boolean, valve_open: boolean, active_command: object | null },
 *   onStop: () => void,
 *   isStopping: boolean,
 *   children?: import('react').ReactNode,
 * }} props
 */
export function ValveCard({ status, onStop, isStopping, children }) {
  const command = status.active_command;
  const open = status.valve_open;

  return (
    <Card
      variant={open ? 'hero' : 'default'}
      eyebrow="Válvula"
      title={open ? 'Regando ahora' : 'Válvula cerrada'}
      className="valve-card"
      action={
        status.online ? (
          <StatusBadge tone={open ? 'info' : 'ok'} pulse>
            Nodo en línea
          </StatusBadge>
        ) : (
          <StatusBadge tone="off" icon="wifiOff">
            Nodo desconectado
          </StatusBadge>
        )
      }
    >
      {open && <ValveDial command={command} />}

      {open && command && (
        <p className="valve-card__detail">
          {ORIGIN_LABELS[command.origin]} · {formatDuration(command.duration_s)} · se apaga sola a
          las <strong>{formatTime(command.ends_at)}</strong>
        </p>
      )}
      {open && typeof command?.water_volume_l === 'number' && (
        <p className="valve-card__water">
          <Icon name="waves" size={20} />
          <AnimatedNumber value={command.water_volume_l} format={formatLiters} />
          <span>litros en este riego · caudal de ejemplo</span>
        </p>
      )}
      {open && (
        <Button
          variant="danger"
          size="lg"
          icon="close"
          block
          onClick={onStop}
          disabled={isStopping || !status.online}
        >
          {isStopping ? 'Enviando orden…' : 'Apagar ahora'}
        </Button>
      )}
      {!open && children}
      {!status.online && (
        <p className="field__error">
          El nodo está desconectado: no recibe órdenes. Si estaba regando, se apagará solo al
          cumplir el tiempo.
        </p>
      )}
    </Card>
  );
}
