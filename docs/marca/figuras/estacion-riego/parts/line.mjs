/**
 * La línea de agua sobre el banco, de izquierda a derecha: unión de entrada, llave de bola
 * manual, filtro, manómetro sobre una te, electroválvula normalmente cerrada (la que
 * acciona el relé), flujómetro con rueda de paletas a la vista y reductor al tubo de goteo.
 */
import { A, G, k } from '../../comun/kit.mjs';
import { Dots, Ln, R, S, at, ball, disc, frameX, post, put, slab, tube, turned } from '../draw.mjs';
import { AT, CLAMPS, LINE_TO, LINE_Y, LINE_Z, P, PIPE_R } from '../scene.mjs';

/** Puntos que la figura viva necesita: aguja del manómetro, ventana del flujómetro, bobina. */
export const LINE = {};

const on = (x, z = LINE_Z) => [x, LINE_Y, z];
/** Los accesorios son de la tubería: el audit no cuenta como choque que el tubo llegue a ellos. */
const OWNER = 'line.pipe';
const HEX = 6;

function unionInlet() {
  const F = frameX(on(AT.union));
  disc('line.union.nut', F, -2, 2, PIPE_R * 1.55, { tone: 'mid' }, { steps: HEX });
  disc('line.union.tail', F, -4, -2, PIPE_R * 1.2, { tone: 'lo' }, { steps: 28 });
  return null;
}

function ballValve() {
  const F = frameX(on(AT.ball));
  disc('ball.hex.in', F, -11, -8, 4.4, { tone: 'mid' }, { owner: OWNER, steps: HEX });
  // La llave rosca directo al filtro: su salida hexagonal llega hasta la cara del filtro.
  const outlet = AT.filter - 12 - AT.ball;
  disc('ball.hex.out', F, 8, outlet, 4.4, { tone: 'mid' }, { owner: OWNER, steps: HEX });
  turned('ball.body', F, [[-8, 4.2], [-6, 5.4, 1], [-3, 6.4, 1], [0, 6.8, 1], [3, 6.4, 1], [6, 5.4, 1], [8, 4.2]], { tone: 'mid' }, { owner: OWNER, steps: 48 });
  const stemFrom = LINE_Z + Math.sqrt(6.8 ** 2 - 1.4 ** 2);
  post('ball.stem', [AT.ball, LINE_Y], 1.4, stemFrom, 21 - stemFrom, { tone: 'mid' }, { steps: 16 });
  post('ball.stem.nut', [AT.ball, LINE_Y], 2.2, 21, 1.4, { tone: 'mid' }, { steps: HEX });
  const lever = { x: AT.ball - 2.6, y: LINE_Y - 1.5, w: 20, d: 3, r: 1.2 };
  slab('ball.lever', lever, 22.4, 1.6, { tone: 'hi' }, { steps: 3, bevel: 0.4, extra: Dots([at([AT.ball, LINE_Y, 24])], { size: 0.5, tone: 'hi' }) });
  slab('ball.grip', { x: lever.x + 12, y: lever.y - 0.6, w: 8.4, d: 4.2, r: 1.8 }, 24, 1.4, { tone: 'mid' }, { steps: 4, bevel: 0.4 });
  return { gap: [AT.ball - 11, AT.ball + outlet] };
}

function filter() {
  const F = frameX(on(AT.filter));
  const profile = [[-12, 4.4], [-11.2, 6.6, 1], [-10.2, 8.4, 1], [-9, 9], [9, 9], [10.2, 8.4, 1], [11.2, 6.6, 1], [12, 4.4]];
  const ribs = G.ribsOf(F, -6, 6, 9, 40, P, { fade: [0.1, 0.55], seams: true });
  turned('filter.body', F, profile, { tone: 'mid' }, { owner: OWNER, steps: 64, inner: k.fadedSvg(ribs, { tone: 'lo' }) });
  // Cuna sobre la que descansa el filtro: sostiene el extremo izquierdo de la línea.
  slab('filter.cradle', { x: AT.filter - 6, y: LINE_Y - 5, w: 12, d: 10, r: 1 }, 0, LINE_Z - 9, { tone: 'lo' }, { steps: 3, bevel: 0.4 });
  return { gap: [AT.filter - 12, AT.filter + 12] };
}

function gauge() {
  const TEE_R = 4.6;
  ball('gauge.tee', on(AT.gauge), TEE_R, { tone: 'mid' }, { owner: OWNER });
  const stemFrom = LINE_Z + Math.sqrt(TEE_R ** 2 - 1.6 ** 2);
  post('gauge.stem', [AT.gauge, LINE_Y], 1.6, stemFrom, 21 - stemFrom, { tone: 'mid' }, { steps: 16 });
  post('gauge.socket', [AT.gauge, LINE_Y], 3, 21, 3, { tone: 'mid' }, { steps: HEX });
  const CASE_R = 10;
  const top = 31;
  const [x, y] = [AT.gauge, LINE_Y];
  const ticks = k.radialTicks(x, y, CASE_R - 2.6, 40, 10, top, [1, 2.2], P, LINE.gaugeFrom, LINE.gaugeSpan);
  post('gauge.case', [x, y], CASE_R, 24, top - 24, { tone: 'hi' }, {
    steps: 64,
    bevel: 0.6,
    inner: Ln(k.sideArc(x, y, CASE_R, top - 1.6, P, 32), { tone: 'faint' }),
    extra:
      Ln(k.ring(x, y, CASE_R - 1.4, top, P, 56), { tone: 'lo' }) +
      Ln(k.ring(x, y, CASE_R - 2.6, top, P, 56), { tone: 'faint' }) +
      Ln(ticks.minor, { tone: 'lo' }) +
      Ln(ticks.major, { tone: 'mid' }) +
      Ln(k.ring(x, y, 1.2, top, P, 12), { tone: 'mid' }),
  });
  LINE.gauge = { centre: [x, y, top + 0.2], length: CASE_R - 3.4, tail: 2 };
  const shift = Math.sqrt(TEE_R ** 2 - PIPE_R ** 2);
  return { gap: [AT.gauge - shift, AT.gauge + shift] };
}

function solenoid() {
  const x = AT.solenoid;
  const block = { x: x - 12, y: LINE_Y - 7, w: 24, d: 14, r: 1.5 };
  for (const dx of [-8, 8]) slab('solenoid.foot', { x: x + dx - 2.5, y: LINE_Y - 5, w: 5, d: 10, r: 0.8 }, 0, 3, { tone: 'lo' }, { steps: 2 });
  slab('solenoid.block', block, 3, 16, { tone: 'mid' }, {
    steps: 3,
    bevel: 0.6,
    inner: Ln(k.sideSeam(block, 6, P, 3), { tone: 'faint' }),
    extra: Dots(k.corners(block, 2.6).map(([px, py]) => at([px, py, 19])), { size: 0.45 }),
  });
  disc('solenoid.port.in', frameX(on(x - 12)), -3.5, 0, 4.4, { tone: 'mid' }, { owner: OWNER, steps: HEX });
  disc('solenoid.port.out', frameX(on(x + 12)), 0, 3.5, 4.4, { tone: 'mid' }, { owner: OWNER, steps: HEX });
  post('solenoid.bonnet', [x, LINE_Y], 4.6, 19, 3, { tone: 'mid' }, { steps: 32 });
  const coil = post('solenoid.coil', [x, LINE_Y], 8, 22, 14, { tone: 'hi' }, {
    steps: 64,
    bevel: 0.6,
    inner: Ln(k.sideArc(x, LINE_Y, 8, 24.4, P, 32) + k.sideArc(x, LINE_Y, 8, 33.6, P, 32), { tone: 'faint' }),
    attrs: ' data-part="coil"',
  });
  post('solenoid.nut', [x, LINE_Y], 3.2, 36, 2, { tone: 'mid' }, { steps: HEX, extra: Dots([at([x, LINE_Y, 38])], { size: 0.5, tone: 'hi' }) });
  const plug = { x: x - 4, y: LINE_Y - 8 - 6, w: 8, d: 6, r: 0.8 };
  slab('solenoid.plug', plug, 24, 10, { tone: 'mid' }, { steps: 3, bevel: 0.4, extra: Ln(k.ring(x, plug.y + 3, 1.2, 34, P, 12), { tone: 'lo' }) + Dots([at([x, plug.y + 3, 34])], { size: 0.45 }) });
  const out = G.frameOf([x, plug.y, 29], [0, -1, 0], [1, 0, 0], [0, 0, 1]);
  disc('solenoid.plug.gland', out, 0, 2.2, 1.9, { tone: 'mid' }, { steps: HEX });
  turned('solenoid.plug.dome', out, [[2.2, 1.6], [3, 1.4, 1], [3.6, 1.1]], { tone: 'mid' }, { steps: 20 });
  LINE.coil = coil;
  LINE.plug = [x, plug.y - 3.6, 29];
  return { gap: [x - 15.5, x + 15.5] };
}

function flowMeter() {
  const x = AT.flow;
  const HOUSING_R = 9.5;
  const top = 20;
  post('flow.base', [x, LINE_Y], HOUSING_R + 1, 0, 1.6, { tone: 'lo' }, { steps: 48 });
  const housing = post('flow.housing', [x, LINE_Y], HOUSING_R, 1.6, top - 1.6, { tone: 'mid' }, { steps: 64, inner: Ln(k.sideArc(x, LINE_Y, HOUSING_R, 4, P, 32), { tone: 'faint' }) });
  const PAD_R = 4.2;
  const PAD_TO = HOUSING_R + 2.2;
  for (const sign of [-1, 1]) {
    const F = G.frameOf(on(x), [sign, 0, 0], [0, 1, 0], [0, 0, 1]);
    const shape = R.solid(A.disc(F, Math.sqrt(HOUSING_R ** 2 - PAD_R ** 2) - 0.2, PAD_TO, PAD_R, { name: 'flow.pad', cut: housing.shapes[0], seated: true }));
    put('flow.pad', on(x + sign * (HOUSING_R + 1)), S(G.saddleOf(F, PAD_R, HOUSING_R, PAD_TO, P), { tone: 'mid' }), [shape]);
    disc('flow.port', F, PAD_TO, PAD_TO + 2.4, 4.4, { tone: 'mid' }, { owner: OWNER, steps: HEX });
  }
  const BEZEL_T = 1.6;
  const screws = Array.from({ length: 6 }, (_, i) => {
    const angle = (i / 6) * Math.PI * 2 + 0.3;
    return [x + Math.cos(angle) * 8.4, LINE_Y + Math.sin(angle) * 8.4];
  });
  post('flow.bezel', [x, LINE_Y], HOUSING_R, top, BEZEL_T, { tone: 'mid' }, {
    steps: 64,
    bevel: 0.4,
    extra: Ln(k.ring(x, LINE_Y, 6.8, top + BEZEL_T, P, 48), { tone: 'lo' }) + Dots(screws.map(([sx, sy]) => at([sx, sy, top + BEZEL_T])), { size: 0.45, tone: 'hi' }),
  });
  LINE.flow = { centre: [x, LINE_Y, top + BEZEL_T], window: 6.8, hub: 1.2, blade: 5.9 };
  const reach = PAD_TO + 2.4;
  return { gap: [x - reach, x + reach] };
}

function reducer() {
  const F = frameX(on(AT.reducer));
  turned('line.reducer', F, [[-4, 3.6], [0, 3.6], [1.4, 3.2, 1], [3.6, 2.2, 1], [5, 1.9], [6.4, 1.9], [6.4, 1.6], [9, 1.5]], { tone: 'mid' }, { steps: 40 });
  return null;
}

function clamps() {
  return CLAMPS.map((cx) => {
    const bottom = LINE_Z - PIPE_R - 1.2;
    slab('clamp.block', { x: cx - 3.5, y: LINE_Y - 6, w: 7, d: 12, r: 1 }, 0, bottom, { tone: 'lo' }, { owner: OWNER, steps: 3, bevel: 0.4, extra: Dots([at([cx, LINE_Y - 4, bottom]), at([cx, LINE_Y + 4, bottom])], { size: 0.4 }) });
    disc('clamp.strap', frameX(on(cx)), -1.2, 1.2, PIPE_R + 1.2, { tone: 'mid' }, { owner: OWNER, steps: 40 });
    return [cx - 1.2, cx + 1.2];
  });
}

/** Dibuja la línea de agua y devuelve la ruta del tubo de goteo que sale del reductor. */
export function waterLine() {
  LINE.gaugeFrom = (-135 * Math.PI) / 180;
  LINE.gaugeSpan = (270 * Math.PI) / 180;
  const start = AT.union + 2;
  const gaps = [unionInlet(), ballValve(), filter(), gauge(), solenoid(), flowMeter(), reducer()].filter(Boolean).map(({ gap }) => gap);
  gaps.push(...clamps());
  tube(OWNER, [on(start), on(LINE_TO)], PIPE_R, { gaps: gaps.map(([a, b]) => [a - start, b - start]), tone: 'hi', maxLength: 14 });
  return on(AT.reducer + 9);
}
