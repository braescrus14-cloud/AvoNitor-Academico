/**
 * Guion de la escena 3D de «Riego seguro». Cada salvaguarda (content.js, `SAFEGUARDS`) se
 * cuenta en un ciclo de `SAFETY_LOOP_S` segundos que se repite. El tiempo va acelerado: una
 * orden de `DEMO_ORDER_MIN` minutos se cumple en `DEMO_ORDER_S` segundos. Es una ilustración
 * de lo que hace el firmware, no un riego real.
 */

/** Duración de cada ciclo de la escena. */
export const SAFETY_LOOP_S = 8;
/** Orden de riego de ejemplo y lo que dura en la escena. */
export const DEMO_ORDER_MIN = 10;
const DEMO_ORDER_S = 5;
/** Cuándo se enciende el nodo, se abre la válvula y se cae la señal dentro del ciclo. */
const BOOT_S = 1.6;
const OPEN_S = 0.8;
const SIGNAL_LOST_S = 3.2;
/** El firmware corta el riego apenas nota que perdió la conexión. */
const CUT_DELAY_S = 0.3;

/**
 * Estado de la escena en el segundo `elapsed` del ciclo.
 *
 * @param {'boot' | 'timer' | 'offline'} scenario
 * @param {number} elapsed Segundos desde que empezó el ciclo (se repite cada `SAFETY_LOOP_S`).
 * @returns {{
 *   booting: boolean,
 *   online: boolean,
 *   valveOpen: boolean,
 *   remaining: number | null,
 *   message: string,
 * }} `remaining` es la parte de la orden que falta (1 a 0), o `null` sin orden.
 */
export function safetyFrame(scenario, elapsed) {
  const t = ((elapsed % SAFETY_LOOP_S) + SAFETY_LOOP_S) % SAFETY_LOOP_S;

  if (scenario === 'boot') {
    const booting = t < BOOT_S;
    return {
      booting,
      online: !booting,
      valveOpen: false,
      remaining: null,
      message: booting ? 'Encendiendo el nodo…' : 'Nodo listo: la válvula arrancó cerrada',
    };
  }

  if (scenario === 'timer') {
    const closeAt = OPEN_S + DEMO_ORDER_S;
    const valveOpen = t >= OPEN_S && t < closeAt;
    return {
      booting: false,
      online: true,
      valveOpen,
      remaining: t < OPEN_S ? 1 : Math.max(0, 1 - (t - OPEN_S) / DEMO_ORDER_S),
      message: valveOpen
        ? `Regando · orden de ${DEMO_ORDER_MIN} min`
        : t < OPEN_S
          ? 'Llega una orden de riego'
          : 'Se cumplió el tiempo: se cerró sola',
    };
  }

  const online = t < SIGNAL_LOST_S;
  const valveOpen = t >= OPEN_S && t < SIGNAL_LOST_S + CUT_DELAY_S;
  return {
    booting: false,
    online,
    valveOpen,
    remaining: t < OPEN_S ? 1 : Math.max(0, 1 - (t - OPEN_S) / DEMO_ORDER_S),
    message: online
      ? t < OPEN_S
        ? 'Llega una orden de riego'
        : `Regando · orden de ${DEMO_ORDER_MIN} min`
      : 'Se perdió la conexión: el nodo cortó el riego',
  };
}
