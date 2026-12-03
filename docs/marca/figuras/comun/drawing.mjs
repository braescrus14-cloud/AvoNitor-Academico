/**
 * Ayudantes de dibujo compartidos por las figuras: cada uno dibuja una pieza con el kit y
 * registra su forma real en el `recorder` del audit, para que el orden de pintado salga de
 * la geometría y no a ojo. Cada figura crea los suyos con su cámara: `drawing(P, 'pieza')`.
 */
import { A, G, T, k } from './kit.mjs';

/**
 * @param {object} P Proyección de la figura (`k.fitProjection`).
 * @param {string} piece Nombre de la pieza para el audit (todas las partes son una sola).
 */
export function drawing(P, piece) {
  const R = A.recorder(P);
  const KS = G.scaleOf(P);
  const at = (point) => k.iso(point, P);
  const S = (paths, style) => k.solidSvg(paths, style);
  const Ln = (d, style) => k.lineSvg(d, style);
  const Dots = (points, style) => k.dotsSvg(points, style);

  /** Agrega un ítem al orden de pintado con sus formas. `extra` va tras el sólido (tornillos, líneas). */
  function put(name, ref, svg, shapes = [], { bias = 0, ...rest } = {}) {
    return R.put({ name: R.nameFor(name), at: ref, bias, svg, shapes, piece, ...rest });
  }

  /** Caja redondeada parada en el piso (`slabOf`). */
  function slab(name, plan, z, h, style = {}, { steps = 3, bevel = 0.5, extra = '', inner = '', bias = 0, owner, attrs } = {}) {
    const shape = R.solid(A.slab(plan, z, h, { name, owner }, steps));
    return put(name, [plan.x + plan.w / 2, plan.y + plan.d / 2, z + h / 2], S(k.slabOf(plan, z, h, P, steps, bevel), { tone: 'mid', ...style, inner }) + extra, [shape], { bias, attrs });
  }

  /** Cilindro de eje vertical parado en el piso. */
  function post(name, [x, y], r, z, h, style = {}, { steps = 28, bevel = 0, extra = '', inner = '', bias = 0, owner, attrs } = {}) {
    const shape = R.solid(A.cylinder(x, y, r, z, h, { name, owner }));
    return put(name, [x, y, z + h / 2], S(k.cylinder(x, y, r, z, h, P, steps, bevel), { tone: 'mid', ...style, inner }) + extra, [shape], { bias, attrs });
  }

  /** Pieza torneada sobre cualquier eje: el perfil `[s, r]` se cierra al eje en ambos extremos. */
  function turned(name, F, profile, style = {}, { extra = '', inner = '', bias = 0, owner, smooth, steps, bevel = 0, attrs, cut, seated } = {}) {
    const options = { bevel, ...(smooth !== undefined ? { smooth } : {}), ...(steps ? { steps } : {}) };
    const shape = R.solid(A.solid(F, profile, { name, owner, cut, seated, radius: smooth && smooth.radius ? smooth.radius : null }));
    const mid = (profile[0][0] + profile[profile.length - 1][0]) / 2;
    return put(name, G.add3(F.o, G.mul3(F.a, mid)), S(G.solidOf(profile, F, P, options), { tone: 'mid', ...style, inner }) + extra, [shape], { bias, attrs });
  }

  /** Disco corto sobre el eje del marco: bridas, tuercas, botones. */
  const disc = (name, F, s0, s1, r, style = {}, options = {}) => turned(name, F, [[s0, r], [s1, r]], style, options);

  /** Esfera: tes, codos y remates. */
  function ball(name, c, r, style = {}, { bias = 0, extra = '', owner } = {}) {
    const shape = R.solid(A.ball(c, r, { name, owner }));
    return put(name, c, S(G.sphereOf(c, r, P, { steps: 40 }), { tone: 'mid', ...style }) + extra, [shape], { bias });
  }

  /** Placa plana de contorno convexo en cualquier plano (`F.a` es su normal). */
  function plate(name, F, outline, s0, s1, style = {}, { extra = '', bias = 0, owner, attrs } = {}) {
    const shape = R.solid(A.prism(F, outline, s0, s1, { name, owner }));
    const [cu, cv] = outline.reduce(([u, v], [pu, pv]) => [u + pu / outline.length, v + pv / outline.length], [0, 0]);
    return put(name, G.pointOf(F, (s0 + s1) / 2, cu, cv), S(G.prismOf(F, outline, s0, s1, P), { tone: 'mid', ...style }) + extra, [shape], { bias, attrs });
  }

  /**
   * Tubo o cable: se redondean las esquinas, se registra la ruta y se dibuja en trozos que se
   * ordenan cada uno a su profundidad. `gaps` son los tramos tapados por accesorios.
   */
  function tube(name, control, r, { bend = 2.6, gaps = [], tone = 'hi', limp = false, rims, maxLength = 16, rings, ends = [true, true], dots = [false, false], bias = 0, touch, bundle, attrs = '' } = {}) {
    const route = G.fillet(control, Math.max(r * bend, 2), 10, { P, tube: r });
    R.route(name, route, r, { gaps, limp, rims, piece, ends, touch, bundle });
    T.tubePieces(route, r, P, { maxLength, spacing: Math.max(0.5, Math.min(1.6, r * 0.5)), gaps, ...(rings ? { rings } : {}) }).forEach((chunk, index) =>
      put(`${name}:${index}`, chunk.mid, T.tubeSvg(chunk, { tone }), [A.tube(chunk.points, chunk.radii, { name, owner: name, limp, touch, bundle })], { bias, route: name, attrs }),
    );
    dots.forEach((on, index) => {
      if (!on) return;
      const end = index ? route[route.length - 1] : route[0];
      const size = Math.max(0.5, r * KS * 0.9);
      put(`${name}.end`, end, Dots([at(end)], { size, tone: 'hi' }), [A.ball(end, size / KS, { name: `${name}.end`, owner: name })], { bias: bias + 0.15 });
    });
    return route;
  }

  return {
    R,
    V: G.viewOf(P),
    KS,
    at,
    S,
    Ln,
    Dots,
    path3: (points, closed = false) => k.pathOf(points.map(at), closed),
    /** Marcos con el eje a lo largo de +x, +y, +z o −y; `u` y `v` fijos para que los ángulos signifiquen algo. */
    frameX: (o) => G.frameOf(o, [1, 0, 0], [0, 1, 0], [0, 0, 1]),
    frameY: (o) => G.frameOf(o, [0, 1, 0], [0, 0, 1], [1, 0, 0]),
    frameZ: (o) => G.frameOf(o, [0, 0, 1], [1, 0, 0], [0, 1, 0]),
    frameNegY: (o) => G.frameOf(o, [0, -1, 0], [1, 0, 0], [0, 0, 1]),
    put,
    slab,
    post,
    turned,
    disc,
    ball,
    plate,
    tube,
  };
}
