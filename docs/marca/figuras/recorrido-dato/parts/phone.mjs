/**
 * El celular en su base: la base con su labio, el respaldo inclinado y el teléfono, con la
 * pantalla, la cámara, el parlante y la tarjeta de la notificación que llega en «Avisa».
 */
import { G, k } from '../../comun/kit.mjs';
import { Dots, Ln, at, plate, slab } from '../draw.mjs';
import { DOCK, DOCK_H, P } from '../scene.mjs';

/** Puntos del celular que usan los cables, la ruta del dato y la figura viva. */
export const PHONE_LIVE = {};

/** Inclinación del teléfono hacia atrás. */
const LEAN = (20 * Math.PI) / 180;
const PHONE = { w: 18, h: 36, t: 1.8, r: 3 };

/** Rectángulo de esquinas redondeadas en el plano (u, v), en sentido antihorario. */
function rounded(u0, v0, u1, v1, r, steps = 5) {
  const corners = [
    [u1 - r, v0 + r, -Math.PI / 2],
    [u1 - r, v1 - r, 0],
    [u0 + r, v1 - r, Math.PI / 2],
    [u0 + r, v0 + r, Math.PI],
  ];
  return corners.flatMap(([cu, cv, a0]) =>
    Array.from({ length: steps + 1 }, (_, i) => {
      const a = a0 + (i / steps) * (Math.PI / 2);
      return [cu + Math.cos(a) * r, cv + Math.sin(a) * r];
    }),
  );
}

/** Dibuja la base, el respaldo, el teléfono y su labio. */
export function phone() {
  const toward = k.towardViewer(P);
  const facing = [toward[0], toward[1], 0];
  const across = [-toward[1], toward[0], 0];
  const normal = G.add3(G.mul3(facing, Math.cos(LEAN)), [0, 0, Math.sin(LEAN)]);
  const up = G.add3(G.mul3(facing, -Math.sin(LEAN)), [0, 0, Math.cos(LEAN)]);
  const base = [DOCK.x + DOCK.w / 2, DOCK.y + DOCK.d / 2 - 2, DOCK_H];
  slab('dock.base', DOCK, 0, DOCK_H, { tone: 'lo' }, { steps: 4, bevel: 0.6, inner: Ln(k.sideSeam(DOCK, 1.4, P, 4), { tone: 'faint' }) });

  const F = G.frameOf(base, normal, across, up);
  const point = (u, v, s = PHONE.t) => G.add3(G.add3(G.add3(base, G.mul3(normal, s)), G.mul3(across, u)), G.mul3(up, v));
  const onScreen = (points, closed = false) => k.pathOf(points.map(([u, v]) => at(point(u, v))), closed);
  const half = PHONE.w / 2;
  plate('dock.support', F, rounded(-6, 0.6, 6, 27, 1.6), -1.4, 0, { tone: 'lo' });
  const screen = onScreen(rounded(-half + 1, 2.6, half - 1, PHONE.h - 3.4, 2), true);
  const rules = [8, 5].map((w, i) => onScreen([[-half + 6.4, 27.6 - i * 2.2], [-half + 6.4 + w, 27.6 - i * 2.2]])).join('');
  PHONE_LIVE.notice = onScreen(rounded(-half + 2.4, 23, half - 2.4, 30, 1.2), true);
  const speaker = onScreen([[-2.4, PHONE.h - 1.8], [2.4, PHONE.h - 1.8]]);
  PHONE_LIVE.item = plate('phone.body', F, rounded(-half, 0, half, PHONE.h, PHONE.r), 0, PHONE.t, { tone: 'hi' }, {
    extra: Ln(screen, { tone: 'lo' }) + Ln(speaker, { tone: 'lo' }) + Dots([at(point(3.8, PHONE.h - 1.8))], { size: 0.5 }),
    attrs: ' data-station="3"',
  });
  PHONE_LIVE.rules = Ln(rules, { tone: 'lo', free: true }) + Dots([at(point(-half + 4.2, 26.5))], { size: 0.7, tone: 'hi' });
  const lipFrame = G.frameOf(G.add3(base, G.mul3(facing, PHONE.t / Math.cos(LEAN) + 0.1)), [0, 0, 1], across, facing);
  plate('dock.lip', lipFrame, rounded(-half, 0, half, 2.4, 0.8, 2), 0, 3, { tone: 'lo' });
  PHONE_LIVE.anchor = point(0, PHONE.h * 0.6);
  PHONE_LIVE.cable = [DOCK.x + DOCK.w / 2, DOCK.y, 2];
}
