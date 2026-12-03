/**
 * Reparte las etiquetas de los nodos para que no se tapen. Funciones puras: reciben los
 * rectángulos en pantalla (px) y devuelven cuántos «pisos» sube cada etiqueta.
 */

/** Espacio mínimo entre dos etiquetas (px). */
export const LABEL_GAP_PX = 4;
/** Una etiqueta no sube más de esto: con muchos nodos juntos, mejor acercar el mapa. */
export const MAX_LIFT = 3;

/**
 * Pisos que sube cada etiqueta. Las de más abajo en pantalla (más cerca de quien mira) se
 * quedan quietas; una que choca con otra ya puesta sube de a una altura de etiqueta.
 *
 * @param {{ left: number, top: number, width: number, height: number }[]} rects Posición sin
 *   subir, en el mismo orden que las etiquetas.
 * @returns {number[]} Pisos de cada etiqueta (0 = en su sitio).
 */
export function labelLifts(rects) {
  const order = rects
    .map((_, index) => index)
    .sort((a, b) => rects[b].top - rects[a].top || rects[a].left - rects[b].left);
  const placed = [];
  const lifts = rects.map(() => 0);
  for (const index of order) {
    const rect = rects[index];
    const step = rect.height + LABEL_GAP_PX;
    const collides = (top) =>
      placed.some(
        (other) =>
          rect.left < other.left + other.width + LABEL_GAP_PX &&
          rect.left + rect.width + LABEL_GAP_PX > other.left &&
          top < other.top + other.height + LABEL_GAP_PX &&
          top + rect.height + LABEL_GAP_PX > other.top,
      );
    let lift = 0;
    while (lift < MAX_LIFT && collides(rect.top - lift * step)) lift += 1;
    lifts[index] = lift;
    placed.push({ ...rect, top: rect.top - lift * step });
  }
  return lifts;
}
