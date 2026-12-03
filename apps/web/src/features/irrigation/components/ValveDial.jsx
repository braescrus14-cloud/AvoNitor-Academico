import { motion } from 'motion/react';

import { Icon } from '@/components/ui/Icon';
import { useNow } from '@/hooks/useNow';
import { formatCountdown } from '@/lib/format';

const SIZE = 200;
const STROKE = 10;
const RADIUS = (SIZE - STROKE) / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

/**
 * Dial de la válvula abierta: anillo que se vacía con el tiempo restante, cuenta regresiva y
 * agua en movimiento. Con la válvula cerrada no se pinta. El tiempo sale de `ends_at`, que
 * calcula el core; aquí solo se descuenta para mostrarlo.
 *
 * @param {{ command: { issued_at: string, ends_at: string } | null }} props
 */
export function ValveDial({ command }) {
  const now = useNow();
  const totalMs = command ? new Date(command.ends_at) - new Date(command.issued_at) : 0;
  const remainingMs = command ? Math.max(0, new Date(command.ends_at) - now) : 0;
  const fraction = totalMs > 0 ? remainingMs / totalMs : 0;

  return (
    <div className="valve-dial valve-dial--open">
      <div className="valve-dial__water" aria-hidden="true">
        <span />
        <span />
      </div>
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} aria-hidden="true">
        <circle className="valve-dial__track" cx={SIZE / 2} cy={SIZE / 2} r={RADIUS} />
        <motion.circle
          className="valve-dial__ring"
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`}
          strokeDasharray={CIRCUMFERENCE}
          animate={{ strokeDashoffset: CIRCUMFERENCE * (1 - fraction) }}
          transition={{ duration: 0.9, ease: 'linear' }}
        />
      </svg>
      <div className="valve-dial__center">
        <Icon name="drop" size={28} />
        <span className="valve-dial__time tabular" role="timer" aria-live="off">
          {formatCountdown(remainingMs)}
        </span>
        <span className="valve-dial__caption">restante</span>
      </div>
    </div>
  );
}
