import { motion } from 'motion/react';

/**
 * Barra fina que ubica un valor dentro de su rango. Es solo una referencia visual de
 * magnitud: no marca zonas buenas ni malas.
 *
 * @param {{ pct: number | null, tone: string }} props `pct` en 0–100 (ver lib/scale.js).
 */
export function ScaleBar({ pct, tone }) {
  return (
    <div className="scale-bar" style={{ '--bar-color': `var(--var-${tone})` }} aria-hidden="true">
      {pct !== null && (
        <motion.span
          className="scale-bar__fill"
          initial={{ width: 0 }}
          animate={{ width: `${pct}%` }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
        />
      )}
    </div>
  );
}
