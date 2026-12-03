import { describe, expect, it } from 'vitest';

import { safetyFrame } from '../safetyTimeline';
import {
  LINE_BAR_CLOSED,
  LINE_BAR_FLOWING,
  bladesPath,
  dropPath,
  follow,
  gaugeAngle,
  needlePath,
  project,
  stationTargets,
  timerAngle,
} from './stationLive';

/** Cámara con la que se generó station.svg (va en su `data-geometry`). */
const PROJECTION = { origin: [316.02, 242.82], scale: 1.46, azimuth: 40, elevation: 34 };
const GAUGE = { centre: [-92, 40, 31.2], length: 6.6, tail: 2, from: -2.36, span: 4.71, maxBar: 4 };
const TIMER = { centre: [4, -48, 17.2], length: 12, tail: 2.6, spanMin: 12 };

/** Puntos del trazo `M x y L x y` como números. */
const pointsOf = (path) => path.match(/-?\d+(\.\d+)?/g).map(Number);

describe('project', () => {
  it('coincide con la cámara del kit de /anatomy', () => {
    expect(project([0, 0, 0], PROJECTION)).toEqual([316.02, 242.82]);
    const [x, y] = project([-92, 40, 31.2], PROJECTION);
    expect(x).toBeCloseTo(150.22, 2);
    expect(y).toBeCloseTo(148.82, 2);
  });

  it('sube en la pantalla lo que sube en el mundo', () => {
    const low = project([10, 10, 0], PROJECTION);
    const high = project([10, 10, 20], PROJECTION);
    expect(high[0]).toBeCloseTo(low[0], 6);
    expect(high[1]).toBeLessThan(low[1]);
  });
});

describe('needlePath', () => {
  it('en cero apunta hacia −y del cuadrante y deja la cola al otro lado', () => {
    const [tailX, tailY, tipX, tipY] = pointsOf(needlePath(TIMER, 0, PROJECTION));
    const tip = project([4, -48 - 12, 17.2], PROJECTION);
    const tail = project([4, -48 + 2.6, 17.2], PROJECTION);
    expect(tipX).toBeCloseTo(tip[0], 0);
    expect(tipY).toBeCloseTo(tip[1], 0);
    expect(tailX).toBeCloseTo(tail[0], 0);
    expect(tailY).toBeCloseTo(tail[1], 0);
  });
});

describe('gaugeAngle y timerAngle', () => {
  it('el manómetro no se sale de su escala', () => {
    expect(gaugeAngle(0, GAUGE)).toBeCloseTo(GAUGE.from);
    expect(gaugeAngle(GAUGE.maxBar, GAUGE)).toBeCloseTo(GAUGE.from + GAUGE.span);
    expect(gaugeAngle(9, GAUGE)).toBeCloseTo(GAUGE.from + GAUGE.span);
    expect(gaugeAngle(-1, GAUGE)).toBeCloseTo(GAUGE.from);
  });

  it('el temporizador marca los minutos que faltan sobre 12', () => {
    expect(timerAngle(0, TIMER)).toBe(0);
    expect(timerAngle(3, TIMER)).toBeCloseTo(Math.PI / 2);
    expect(timerAngle(10, TIMER)).toBeCloseTo((10 / 12) * 2 * Math.PI);
  });
});

describe('bladesPath y dropPath', () => {
  const FLOW = { centre: [2, 40, 21.6], window: 6.8, hub: 1.2, blade: 5.9 };

  it('dibuja seis paletas y vuelve a la misma figura tras una vuelta', () => {
    const path = bladesPath(FLOW, 0.25, PROJECTION);
    expect(path.match(/M/g)).toHaveLength(6);
    expect(bladesPath(FLOW, 1.25, PROJECTION)).toBe(path);
  });

  it('la gota sale del gotero y acaba en la tierra', () => {
    const drop = { from: [108.4, 6, 47.2], to: [108.4, 6, 27] };
    const tipY = (progress) => pointsOf(dropPath(drop, progress, PROJECTION))[1];
    const soil = project(drop.to, PROJECTION);
    expect(tipY(0)).toBeLessThan(tipY(0.5));
    expect(tipY(1)).toBeCloseTo(soil[1] - 2.4 * 1.5, 0);
    expect(tipY(2)).toBe(tipY(1));
  });
});

describe('stationTargets', () => {
  it('al encender, la válvula está cerrada y el LED de señal en espera', () => {
    const targets = stationTargets(safetyFrame('boot', 0.2), 10);
    expect(targets).toMatchObject({ wifi: 'booting', relay: 'off', flowing: 0, minutes: 0 });
    expect(targets.bar).toBe(LINE_BAR_CLOSED);
  });

  it('mientras riega, el relé se enciende, baja la presión y corre el temporizador', () => {
    const targets = stationTargets(safetyFrame('timer', 3.3), 10);
    expect(targets).toMatchObject({ wifi: 'online', relay: 'on', flowing: 1, wet: 1 });
    expect(targets.bar).toBe(LINE_BAR_FLOWING);
    expect(targets.minutes).toBeCloseTo(5);
  });

  it('sin conexión, el relé se apaga aunque quede tiempo en la orden', () => {
    const targets = stationTargets(safetyFrame('offline', 5), 10);
    expect(targets).toMatchObject({ wifi: 'offline', relay: 'off', flowing: 0 });
    expect(targets.minutes).toBeGreaterThan(0);
  });
});

describe('follow', () => {
  it('se acerca al objetivo sin pasarse y no depende de cómo se parta el tiempo', () => {
    const once = follow(0, 1, 0.2, 0.1);
    let twice = follow(0, 1, 0.1, 0.1);
    twice = follow(twice, 1, 0.1, 0.1);
    expect(once).toBeGreaterThan(0.8);
    expect(once).toBeLessThan(1);
    expect(twice).toBeCloseTo(once, 10);
  });
});
