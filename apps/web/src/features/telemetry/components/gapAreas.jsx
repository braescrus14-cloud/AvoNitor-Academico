import { ReferenceArea } from 'recharts';

/** Un hueco más angosto que esta parte del ancho no lleva rótulo: no cabría. */
const LABELED_GAP_SHARE = 0.08;

/**
 * Sombrea los huecos sin datos de una gráfica de Recharts, con «Sin lecturas» en los anchos.
 * Se usa como hijo directo de la gráfica, porque Recharts solo dibuja sus propios elementos.
 *
 * @param {{ gaps: { from: number, to: number }[], spanMs: number }} props
 */
export function gapAreas({ gaps, spanMs }) {
  return gaps.map((gap) => (
    <ReferenceArea
      key={gap.from}
      x1={gap.from}
      x2={gap.to}
      fill="var(--text-muted)"
      fillOpacity={0.08}
      stroke="none"
      label={
        spanMs > 0 && (gap.to - gap.from) / spanMs >= LABELED_GAP_SHARE
          ? {
              value: 'Sin lecturas',
              position: 'insideTop',
              fill: 'var(--text-muted)',
              fontSize: 11,
            }
          : undefined
      }
    />
  ));
}
