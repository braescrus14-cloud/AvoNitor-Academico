import { MAX_PASSWORD_CHARS, MIN_PASSWORD_CHARS } from '@/lib/passwords';

/**
 * Qué impide cambiar la contraseña, para avisarlo antes de enviar. La API vuelve a revisar
 * todo; esto solo ahorra un viaje con mala señal.
 *
 * @param {{ current: string, next: string, confirm: string }} passwords
 * @returns {string | null} El problema en una frase, o `null` si se puede enviar.
 */
export function passwordProblem({ current, next, confirm }) {
  if (!current) return 'Escriba la contraseña actual.';
  if (next.length < MIN_PASSWORD_CHARS) {
    return `La contraseña nueva debe tener al menos ${MIN_PASSWORD_CHARS} caracteres.`;
  }
  if (next.length > MAX_PASSWORD_CHARS) {
    return `La contraseña nueva puede tener hasta ${MAX_PASSWORD_CHARS} caracteres.`;
  }
  if (next === current) return 'La contraseña nueva debe ser distinta de la actual.';
  if (next !== confirm) return 'Las dos contraseñas nuevas no coinciden.';
  return null;
}
