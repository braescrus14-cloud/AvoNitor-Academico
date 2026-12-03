/**
 * Lo que cambió en un formulario de edición frente al dato original, para enviar en un PATCH
 * solo eso. Los textos se comparan sin espacios a los lados; las listas, sin importar el orden.
 *
 * @param {Record<string, unknown>} original
 * @param {Record<string, unknown>} values Mismas claves que `original` (las que se editan).
 * @returns {Record<string, unknown>} Vacío si no cambió nada.
 */
export function changedFields(original, values) {
  return Object.fromEntries(
    Object.entries(values)
      .map(([key, value]) => [key, typeof value === 'string' ? value.trim() : value])
      .filter(([key, value]) => !sameValue(original[key], value)),
  );
}

function sameValue(before, after) {
  if (Array.isArray(before) && Array.isArray(after)) {
    return before.length === after.length && before.every((item) => after.includes(item));
  }
  return before === after;
}
