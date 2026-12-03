import { motion } from 'motion/react';

const SIZE = 120;
const STROKE = 12;
const RADIUS = (SIZE - STROKE) / 2;
/** El arco ocupa 3/4 de círculo, abierto abajo como un manómetro. */
const ARC_FRACTION = 0.75;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const ARC_LENGTH = CIRCUMFERENCE * ARC_FRACTION;

/**
 * Medidor de arco para un porcentaje de 0 a 100 (p. ej. humedad del suelo). El centro lo
 * dibuja `children`, normalmente el valor y su unidad.
 *
 * @param {{
 *   pct: number | null,
 *   tone?: string,
 *   muted?: boolean,
 *   size?: number,
 *   label: string,
 *   children?: import('react').ReactNode,
 * }} props `pct` en 0–100; `tone` es el sufijo del color `--var-<tone>`; `label` es el
 *   nombre accesible del medidor.
 */
export function RadialGauge({ pct, tone = 'soil', muted = false, size = SIZE, label, children }) {
  const filled = pct === null ? 0 : (pct / 100) * ARC_LENGTH;

  return (
    <div
      className={muted ? 'gauge gauge--muted' : 'gauge'}
      style={{ width: size, height: size, '--gauge-color': `var(--var-${tone})` }}
      role="img"
      aria-label={label}
    >
      <svg viewBox={`0 0 ${SIZE} ${SIZE}`} width={size} height={size} aria-hidden="true">
        <g transform={`rotate(135 ${SIZE / 2} ${SIZE / 2})`}>
          <circle
            className="gauge__track"
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            strokeWidth={STROKE}
            strokeDasharray={`${ARC_LENGTH} ${CIRCUMFERENCE}`}
          />
          <motion.circle
            className="gauge__value"
            cx={SIZE / 2}
            cy={SIZE / 2}
            r={RADIUS}
            strokeWidth={STROKE}
            strokeLinecap="round"
            initial={{ strokeDasharray: `0 ${CIRCUMFERENCE}` }}
            animate={{ strokeDasharray: `${filled} ${CIRCUMFERENCE}` }}
            transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
          />
        </g>
      </svg>
      <div className="gauge__center">{children}</div>
    </div>
  );
}
