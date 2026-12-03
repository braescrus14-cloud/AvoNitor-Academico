/**
 * Los cables que salen del nodo: a la bobina de la electroválvula, a la sonda de humedad
 * y al temporizador; y el tubo de goteo del reductor al gotero. Cada uno arranca en su
 * prensaestopas y termina en el conector de su equipo.
 */
import { tube } from '../draw.mjs';
import { NODE } from './node.mjs';
import { LINE } from './line.mjs';
import { POT_LIVE } from './pot.mjs';
import { TIMER_LIVE } from './timer.mjs';

/** Radio de los cables de control y del tubo de goteo. */
const CABLE_R = 0.9;
const DRIP_R = 1.2;
/** Los cables descansan sobre el banco: centro a un radio sobre la placa. */
const ON_BENCH = CABLE_R;
const BENCH = ['stand.plate'];
/** Carril del cable de la sonda sobre el banco: entre la base del temporizador y la línea. */
const LANE_Y = -26;

export function cables(dripFrom) {
  const valve = NODE.glands.valve.outside;
  const plug = LINE.plug;
  tube('cable.valve', [plug, [plug[0], plug[1] - 8, plug[2]], [plug[0], 2, ON_BENCH], [plug[0], valve[1], ON_BENCH], [plug[0], valve[1], valve[2]], valve], CABLE_R, { tone: 'mid', limp: true, bend: 4, touch: BENCH });

  const probe = NODE.glands.probe.outside;
  const head = POT_LIVE.probe;
  tube('cable.probe', [head, [head[0] - 5, head[1], head[2]], [head[0] - 18, LANE_Y, ON_BENCH], [probe[0] + 12, LANE_Y, ON_BENCH], [probe[0] + 6, probe[1], probe[2]], probe], CABLE_R, { tone: 'mid', limp: true, bend: 4, touch: BENCH });

  const timer = NODE.glands.timer.outside;
  const from = TIMER_LIVE.plug;
  tube('cable.timer', [from, [from[0] - 6, from[1], from[2]], [(from[0] + timer[0]) / 2, from[1], ON_BENCH + 2], [timer[0] + 6, timer[1], timer[2]], timer], CABLE_R, { tone: 'mid', limp: true, bend: 4, touch: BENCH });

  const inlet = POT_LIVE.inlet;
  tube('drip.tube', [dripFrom, [dripFrom[0] + 18, dripFrom[1], dripFrom[2]], [inlet[0] - 16, inlet[1] + 10, dripFrom[2]], [inlet[0] - 16, inlet[1], dripFrom[2]], [inlet[0] - 16, inlet[1], inlet[2]], inlet], DRIP_R, { tone: 'hi', bend: 6 });
}
