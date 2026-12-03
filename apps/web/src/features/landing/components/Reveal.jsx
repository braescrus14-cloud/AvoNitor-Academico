import { motion, useReducedMotion } from 'motion/react';

/** Cuánto sube el bloque al aparecer: lo justo para que se note sin marear. */
const OFFSET_PX = 24;
/** Parte del bloque que debe verse para animarlo. */
const VISIBLE_AMOUNT = 0.2;

/**
 * Hace aparecer su contenido al llegar a él con el desplazamiento, una sola vez. Con
 * `prefers-reduced-motion` se muestra quieto desde el principio.
 *
 * @param {{ delay?: number, className?: string, children: import('react').ReactNode }} props
 *   `delay` en segundos, para escalonar elementos de una misma fila.
 */
export function Reveal({ delay = 0, className, children }) {
  const reduceMotion = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduceMotion ? false : { opacity: 0, y: OFFSET_PX }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: VISIBLE_AMOUNT }}
      transition={{ duration: 0.5, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
