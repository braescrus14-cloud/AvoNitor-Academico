/**
 * Temporizador de cuadrante sobre su base: muestra lo que falta de la orden de riego que
 * lleva el nodo. Una vuelta son `TIMER_SPAN_MIN` minutos; la aguja la pinta la figura viva.
 */
import { k } from '../../comun/kit.mjs';
import { Dots, Ln, at, post, slab } from '../draw.mjs';
import { P, TIMER, TIMER_R, TIMER_SPAN_MIN, TIMER_TOP, TIMER_Z } from '../scene.mjs';

/** Centro del cuadrante, conector del cable y largo de la aguja. */
export const TIMER_LIVE = {};

/** Una marca menor cada 12 s y una mayor por minuto. */
const MINOR_PER_MIN = 5;

export function timer() {
  const [x, y] = [TIMER.x, TIMER.y];
  const base = { x: x - 19, y: y - 19, w: 38, d: 38, r: 4 };
  const screws = k.corners(base, 4);
  slab('timer.base', base, 0, TIMER_Z, { tone: 'lo' }, {
    steps: 6,
    bevel: 0.8,
    inner: Ln(k.sideSeam(base, 2, P, 6), { tone: 'faint' }),
    extra: Ln(screws.map(([sx, sy]) => k.ring(sx, sy, 1.8, TIMER_Z, P, 14)).join(''), { tone: 'lo' }) + Dots(screws.map(([sx, sy]) => at([sx, sy, TIMER_Z])), { size: 0.45 }),
  });
  const ticks = k.radialTicks(x, y, TIMER_R - 2.6, TIMER_SPAN_MIN * MINOR_PER_MIN, MINOR_PER_MIN, TIMER_TOP, [1.2, 2.6], P);
  post('timer.dial', [x, y], TIMER_R, TIMER_Z, TIMER_TOP - TIMER_Z, { tone: 'hi', crease: 'lo' }, {
    steps: 72,
    bevel: 0.8,
    inner: Ln(k.sideArc(x, y, TIMER_R, TIMER_TOP - 3.4, P, 40), { tone: 'faint' }),
    extra:
      Ln(k.knurl(x, y, TIMER_R, TIMER_TOP - 3.4, TIMER_TOP, 84, P, 0.3), { tone: 'lo' }) +
      Ln(k.ring(x, y, TIMER_R - 2.6, TIMER_TOP, P, 72), { tone: 'lo' }) +
      Ln(ticks.minor, { tone: 'lo' }) +
      Ln(ticks.major, { tone: 'mid' }) +
      Ln(k.lineOnTop([x, y - (TIMER_R - 2.6)], [x, y - (TIMER_R - 7)], TIMER_TOP, P), { tone: 'hi' }) +
      Ln(k.ring(x, y, 1.6, TIMER_TOP, P, 16), { tone: 'mid' }),
  });
  const NECK = 3.2;
  const CROWN_R = 2.8;
  const crown = x + TIMER_R - 0.4 + NECK + CROWN_R;
  slab('timer.crown.neck', { x: x + TIMER_R - 0.4, y: y - 2.2, w: NECK, d: 4.4, r: 0.6 }, TIMER_Z + 3, 4, { tone: 'mid' }, { steps: 3 });
  post('timer.crown', [crown, y], CROWN_R, TIMER_Z + 2, 6, { tone: 'mid' }, { steps: 24, extra: Ln(k.knurl(crown, y, CROWN_R, TIMER_Z + 2, TIMER_Z + 8, 18, P), { tone: 'lo' }) });
  const plug = { x: x - TIMER_R - 4.6, y: y - 2.6, w: 5, d: 5.2, r: 0.6 };
  slab('timer.plug', plug, TIMER_Z, 5, { tone: 'mid' }, { steps: 2, bevel: 0.3 });
  TIMER_LIVE.dial = { centre: [x, y, TIMER_TOP + 0.2], length: TIMER_R - 4, tail: 2.6, spanMin: TIMER_SPAN_MIN };
  TIMER_LIVE.plug = [plug.x, y, TIMER_Z + 2.5];
}
