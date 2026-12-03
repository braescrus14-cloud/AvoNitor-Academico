import { describe, expect, it } from 'vitest';

import {
  breakGaps,
  gapThresholdMs,
  intervalMs,
  isolatedIndexes,
  splitNodeRuns,
  timeAxis,
} from './chartGaps';

const HOUR_MS = 3_600_000;

describe('gapThresholdMs', () => {
  it('es tres pasos típicos y nunca menos de 2 min', () => {
    expect(gapThresholdMs([0, HOUR_MS, 2 * HOUR_MS, 10 * HOUR_MS])).toBe(3 * HOUR_MS);
    expect(gapThresholdMs([0, 5_000, 10_000])).toBe(2 * 60_000);
  });

  it('en una serie agrupada y escasa usa el paso del grupo, no la mediana', () => {
    // Error visto: horas sueltas daban mediana de 5 h y un hueco de 15 h se unía con una recta.
    const times = [0, 5, 8, 23, 24].map((hour) => hour * HOUR_MS);
    expect(gapThresholdMs(times)).toBe(15 * HOUR_MS);
    expect(gapThresholdMs(times, intervalMs('1h'))).toBe(3 * HOUR_MS);
  });
});

describe('breakGaps', () => {
  it('corta la línea en un hueco y dice dónde está', () => {
    const rows = [0, 1, 2, 9, 10].map((hour) => ({ time: hour * HOUR_MS, avg: hour }));
    const { rows: out, gaps } = breakGaps(rows, { avg: null });
    expect(gaps).toEqual([{ from: 2 * HOUR_MS, to: 9 * HOUR_MS }]);
    expect(out).toHaveLength(6);
    expect(out[3]).toEqual({ time: 5.5 * HOUR_MS, avg: null });
  });

  it('sin huecos deja la serie igual', () => {
    const rows = [0, 1, 2].map((hour) => ({ time: hour * HOUR_MS, avg: hour }));
    expect(breakGaps(rows, { avg: null })).toEqual({ rows, gaps: [] });
  });
});

describe('splitNodeRuns', () => {
  it('cada tramo de un nodo es su propia línea', () => {
    const rows = [0, 1, 2, 9, 10].map((hour) => ({
      time: hour * HOUR_MS,
      a: hour,
      b: hour < 5 ? null : hour,
    }));
    const { rows: out, lines } = splitNodeRuns(rows, ['a', 'b']);
    expect(lines.map((line) => line.key)).toEqual(['a:0', 'a:1', 'b:0']);
    expect(out[2]).toEqual({ time: 2 * HOUR_MS, 'a:0': 2 });
    expect(out[3]).toEqual({ time: 9 * HOUR_MS, 'a:1': 9, 'b:0': 9 });
  });
});

describe('timeAxis', () => {
  it('en rangos largos marca cada medianoche una sola vez', () => {
    const from = new Date(2026, 10, 15, 13).getTime();
    const { ticks } = timeAxis(from, from + 7 * 24 * HOUR_MS);
    expect(ticks).toHaveLength(7);
    expect(new Set(ticks.map((tick) => new Date(tick).getDate())).size).toBe(7);
    expect(ticks.every((tick) => new Date(tick).getHours() === 0)).toBe(true);
  });

  it('en rangos cortos deja que la gráfica elija las horas', () => {
    expect(timeAxis(0, 24 * HOUR_MS).ticks).toBeUndefined();
  });
});

describe('isolatedIndexes', () => {
  it('marca la lectura suelta entre dos huecos, no las de un tramo', () => {
    const rows = [{ v: 1 }, { v: 2 }, { v: null }, { v: 3 }, { v: null }, { v: 4 }];
    expect([...isolatedIndexes(rows, 'v')]).toEqual([3, 5]);
  });
});
