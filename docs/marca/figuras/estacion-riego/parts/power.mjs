/**
 * Fuente de 12 V entre la caja y la línea de agua: rejillas, placa de datos y LED de
 * encendido. Su cable de continua entra a la caja por un prensaestopas de la pared
 * delantera; el cordón de red sale hacia la izquierda y termina en su enchufe.
 */
import { G, k } from '../../comun/kit.mjs';
import { Dots, Ln, at, disc, slab, tube, turned } from '../draw.mjs';
import { BOX, BOX_WALL, GLAND_Z, P, POWER_GLAND_X, PSU, PSU_H } from '../scene.mjs';

const CORD_R = 0.9;

export function power() {
  const slots = Array.from({ length: 6 }, (_, i) => k.planOutline({ x: PSU.x + 15 + i * 2.6, y: PSU.y + 2.4, w: 1.2, d: PSU.d - 4.8, r: 0.6 }, PSU_H, P, 3)).join('');
  const plate = { x: PSU.x + 2.6, y: PSU.y + 2.4, w: 9.6, d: PSU.d - 4.8, r: 0.6 };
  slab('psu.case', PSU, 0, PSU_H, { tone: 'mid' }, {
    steps: 4,
    bevel: 0.6,
    inner: Ln(k.sideSeam(PSU, 2.4, P, 4), { tone: 'faint' }),
    extra:
      Ln(slots, { tone: 'lo' }) +
      Ln(k.planOutline(plate, PSU_H, P, 3), { tone: 'faint' }) +
      Ln([7, 5, 6].map((w, i) => k.lineOnTop([plate.x + 1.4, plate.y + 1.6 + i * 2], [plate.x + 1.4 + w, plate.y + 1.6 + i * 2], PSU_H, P)).join(''), { tone: 'lo', free: true }) +
      Dots([at([PSU.x + PSU.w - 3, PSU.y + PSU.d - 3, PSU_H])], { size: 0.7, tone: 'hi' }),
  });

  const wallY = BOX.y + BOX.d;
  const F = G.frameOf([POWER_GLAND_X, wallY, GLAND_Z], [0, 1, 0], [1, 0, 0], [0, 0, 1]);
  disc('gland.power.locknut', G.frameOf([POWER_GLAND_X, wallY - BOX_WALL, GLAND_Z], [0, 1, 0], [1, 0, 0], [0, 0, 1]), -1.6, 0, 3.4, { tone: 'lo' }, { steps: 6 });
  disc('gland.power.body', F, 0, 2.6, 3.6, { tone: 'mid' }, { steps: 6 });
  turned('gland.power.dome', F, [[2.6, 2.9], [3.4, 2.6, 1], [4.2, 2], [4.6, 1.5]], { tone: 'mid' }, { steps: 32 });
  const gland = [POWER_GLAND_X, wallY + 4.6, GLAND_Z];
  const dcOut = [PSU.x, PSU.y + 4, 5];
  tube('cable.power', [gland, [gland[0], gland[1] + 3, gland[2]], [dcOut[0] - 6, dcOut[1], dcOut[2]], dcOut], CORD_R, { tone: 'mid', limp: true, bend: 3 });

  const plug = { x: -168, y: PSU.y + 6, w: 9, d: 7, r: 1.4 };
  slab('psu.plug', plug, 0, 6, { tone: 'hi' }, { steps: 3, bevel: 0.4, extra: Dots([at([plug.x + 2.4, plug.y + 2.2, 6]), at([plug.x + 2.4, plug.y + plug.d - 2.2, 6])], { size: 0.5, tone: 'mid' }) });
  const mainsOut = [PSU.x, PSU.y + PSU.d - 3.4, 3];
  tube('cable.mains', [mainsOut, [mainsOut[0] - 4, mainsOut[1], 3], [mainsOut[0] - 12, mainsOut[1], CORD_R], [plug.x + plug.w + 10, plug.y + plug.d / 2, CORD_R], [plug.x + plug.w + 4, plug.y + plug.d / 2, 3], [plug.x + plug.w, plug.y + plug.d / 2, 3]], CORD_R, { tone: 'mid', limp: true, bend: 4, touch: ['stand.plate'] });
}
