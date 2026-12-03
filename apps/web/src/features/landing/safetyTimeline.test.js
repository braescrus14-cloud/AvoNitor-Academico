import { describe, expect, it } from 'vitest';

import { SAFETY_LOOP_S, safetyFrame } from './safetyTimeline';

/** Estados de un ciclo completo, cada décima de segundo. */
const framesOf = (scenario) =>
  Array.from({ length: SAFETY_LOOP_S * 10 }, (_, index) => safetyFrame(scenario, index / 10));

describe('safetyFrame', () => {
  it('al encender el nodo, la válvula nunca se abre', () => {
    expect(framesOf('boot').every((frame) => !frame.valveOpen)).toBe(true);
    expect(safetyFrame('boot', 0).booting).toBe(true);
    expect(safetyFrame('boot', SAFETY_LOOP_S - 0.1).online).toBe(true);
  });

  it('con tiempo máximo, la válvula se cierra sola al cumplirlo', () => {
    const frames = framesOf('timer');
    expect(frames.some((frame) => frame.valveOpen)).toBe(true);
    const closed = frames.filter(
      (frame, index) => index > 0 && frames[index - 1].valveOpen && !frame.valveOpen,
    );
    expect(closed).toHaveLength(1);
    expect(closed[0].remaining).toBe(0);
    expect(frames.at(-1).valveOpen).toBe(false);
  });

  it('sin conexión, la válvula no sigue abierta', () => {
    const frames = framesOf('offline');
    expect(frames.some((frame) => frame.valveOpen)).toBe(true);
    // Puede tardar un instante en notarlo, pero nunca queda abierta sin señal al final.
    const offline = frames.filter((frame) => !frame.online);
    expect(offline.length).toBeGreaterThan(0);
    expect(offline.at(-1).valveOpen).toBe(false);
    expect(offline.filter((frame) => frame.valveOpen).length).toBeLessThanOrEqual(3);
  });

  it('el ciclo se repite', () => {
    expect(safetyFrame('timer', 2)).toEqual(safetyFrame('timer', 2 + SAFETY_LOOP_S));
  });
});
