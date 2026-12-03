import { motion } from 'motion/react';

import { formatNumber } from '@/lib/format';
import { toScalePct } from '@/lib/scale';
import { SOIL_PH } from '@/lib/variables';

/**
 * Escala de pH de 0 a 14 con un marcador en el valor escrito. Las etiquetas (ácido, neutro,
 * alcalino) son la definición química del pH; no dicen si el valor es bueno para el
 * cultivo, eso lo decidiría el core.
 *
 * @param {{ value: number | null }} props `null` mientras no hay un valor válido.
 */
export function PhScale({ value }) {
  const pct = toScalePct(value, SOIL_PH.range);

  return (
    <div className="ph-scale" aria-hidden="true">
      <div className="ph-scale__bar">
        {pct !== null && (
          <motion.span
            className="ph-scale__marker"
            initial={false}
            animate={{ left: `${pct}%` }}
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          >
            {formatNumber(value, SOIL_PH.decimals)}
          </motion.span>
        )}
      </div>
      <div className="ph-scale__labels">
        <span>0 · Ácido</span>
        <span>7 · Neutro</span>
        <span>Alcalino · 14</span>
      </div>
    </div>
  );
}
