import { animate, useReducedMotion } from 'motion/react';
import { useEffect, useRef } from 'react';

/** Duración corta: el número debe sentirse vivo, no hacer esperar al agricultor. */
const COUNT_DURATION_S = 0.6;
/** Clase que hace destellar la cifra al cambiar (definida en ui-live.css). */
const TICK_CLASS = 'is-ticking';

/**
 * Número que se desliza hasta su nuevo valor cuando llega una lectura y destella un
 * instante, para que se note que el dato acaba de cambiar. Escribe directo en el DOM para no
 * volver a pintar React en cada cuadro de la animación.
 *
 * @param {{ value: number, format: (value: number) => string, className?: string }} props
 *   `format` da forma al número (decimales, separadores).
 */
export function AnimatedNumber({ value, format, className = '' }) {
  const nodeRef = useRef(null);
  const previousRef = useRef(value);
  const reduceMotion = useReducedMotion();

  useEffect(() => {
    const node = nodeRef.current;
    const from = previousRef.current;
    previousRef.current = value;
    if (reduceMotion || from === value) {
      node.textContent = format(value);
      return undefined;
    }
    // Quitar la clase y forzar un reflow reinicia el destello aunque lleguen dos cambios
    // seguidos.
    node.classList.remove(TICK_CLASS);
    void node.offsetWidth;
    node.classList.add(TICK_CLASS);
    const controls = animate(from, value, {
      duration: COUNT_DURATION_S,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (latest) => {
        node.textContent = format(latest);
      },
    });
    return () => controls.stop();
  }, [value, format, reduceMotion]);

  return (
    <span ref={nodeRef} className={`tabular ${className}`}>
      {format(value)}
    </span>
  );
}
