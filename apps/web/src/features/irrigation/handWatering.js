/**
 * Riego a mano (manguera o regadera, sin la válvula): revisión del formulario y su mezcla con
 * las órdenes en el historial del nodo. Los mismos límites los vuelve a exigir la API
 * (docs/diseno/datos-api.md, «Riego a mano»).
 */

export const HAND_MAX_MINUTES = 240;
export const HAND_MAX_LITERS = 1000;
export const HAND_NOTES_MAX_LENGTH = 200;

/**
 * Revisa el formulario antes de enviarlo para avisar sin esperar a la red.
 *
 * @param {{ wateredAt: string, minutes: string, liters: string, notes: string }} form
 * @param {Date} now
 * @returns {Record<string, string>} Mensaje por campo; vacío si todo está bien.
 */
export function validateHandWatering({ wateredAt, minutes, liters, notes }, now) {
  const errors = {};
  if (!wateredAt || new Date(wateredAt) > now) {
    errors.wateredAt = 'La fecha no puede estar en el futuro.';
  }
  const duration = Number(minutes);
  if (
    minutes !== '' &&
    (!Number.isInteger(duration) || duration < 1 || duration > HAND_MAX_MINUTES)
  ) {
    errors.minutes = `Escriba minutos enteros entre 1 y ${HAND_MAX_MINUTES}.`;
  }
  const water = Number(liters);
  if (liters !== '' && (Number.isNaN(water) || water <= 0 || water > HAND_MAX_LITERS)) {
    errors.liters = `Escriba más de 0 y hasta ${HAND_MAX_LITERS} litros.`;
  }
  if (notes.length > HAND_NOTES_MAX_LENGTH) {
    errors.notes = `Máximo ${HAND_NOTES_MAX_LENGTH} caracteres.`;
  }
  return errors;
}

/**
 * Cuerpo de `POST /irrigation/hand-waterings`. Lo que no se escribió va en `null`.
 *
 * @param {string} nodeId
 * @param {{ wateredAt: string, minutes: string, liters: string, notes: string }} form
 */
export function handWateringPayload(nodeId, { wateredAt, minutes, liters, notes }) {
  return {
    node_id: nodeId,
    watered_at: new Date(wateredAt).toISOString(),
    duration_min: minutes === '' ? null : Number(minutes),
    // La API guarda un decimal: 12,34 L se envía como 12,3.
    water_l: liters === '' ? null : Math.round(Number(liters) * 10) / 10,
    notes: notes.trim() || null,
  };
}

/**
 * Órdenes por válvula y riegos a mano en una sola lista, el más reciente arriba.
 *
 * @param {object[]} commands Elementos de `GET /irrigation/commands`.
 * @param {object[]} handWaterings Elementos de `GET /irrigation/hand-waterings`.
 * @returns {({ kind: 'command', at: string, item: object } | { kind: 'hand', at: string, item: object })[]}
 */
export function irrigationLog(commands, handWaterings) {
  return [
    ...commands.map((item) => ({ kind: 'command', at: item.issued_at, item })),
    ...handWaterings.map((item) => ({ kind: 'hand', at: item.watered_at, item })),
  ].sort((a, b) => new Date(b.at) - new Date(a.at));
}
