import { parseDecimalInput } from '@/lib/format';

/** Identificador de los tópicos MQTT (`contracts/mqtt-topics.md`): `finca-uts`, `nodo-01`. */
export const PUBLIC_ID_PATTERN = /^[a-z0-9]+(-[a-z0-9]+)*$/;
export const PUBLIC_ID_HINT =
  'Minúsculas, números y guiones. Es el mismo que se configura en el portal del nodo.';

/**
 * Error de un identificador público mientras se escribe, o `undefined` si está bien o vacío.
 *
 * @param {string} value
 */
export const publicIdError = (value) =>
  value && !PUBLIC_ID_PATTERN.test(value) ? 'Use minúsculas, números y guiones.' : undefined;

/**
 * Error de un número opcional escrito a mano, o `undefined` si está bien o vacío.
 *
 * @param {string} value
 */
export const decimalError = (value) =>
  Number.isNaN(parseDecimalInput(value)) ? 'Escriba un número (coma o punto).' : undefined;
