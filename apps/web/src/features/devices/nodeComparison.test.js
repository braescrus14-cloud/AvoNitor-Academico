import { describe, expect, it } from 'vitest';

import { compareNodes, widestGap } from './nodeComparison';

const MINUTE_MS = 60_000;
const to = Date.parse('2026-11-26T15:00:00Z');
const from = to - 60 * MINUTE_MS;
const gapMs = 15 * MINUTE_MS;
const point = (minutesAgo, avg) => ({
  ts: new Date(to - minutesAgo * MINUTE_MS).toISOString(),
  avg,
});

const chart = {
  series: [
    {
      key: 'n1',
      label: 'Nodo 01',
      tone: 'node-1',
      points: [point(60, 30), point(30, 34), point(0, 38)],
    },
    // Dejó de enviar hace 40 min.
    { key: 'n2', label: 'Nodo 02', tone: 'node-2', points: [point(60, 31), point(40, 29)] },
    { key: 'n3', label: 'Nodo 03', tone: 'node-3', points: [] },
  ],
};

describe('compareNodes', () => {
  it('da el valor de ahora, el resumen y el cambio de la ventana de cada nodo', () => {
    const [first] = compareNodes(chart, { from, to, at: to, gapMs });
    expect(first.value).toBe(38);
    expect(first.lastSeen).toBeNull();
    expect(first.summary).toMatchObject({ min: 30, max: 38, avg: 34 });
    expect(first.trend).toEqual({ delta: 8, spanMs: 60 * MINUTE_MS });
  });

  it('sin dato a esa hora, guarda la última lectura para decir desde cuándo no envía', () => {
    const [, second, third] = compareNodes(chart, { from, to, at: to, gapMs });
    expect(second.value).toBeNull();
    expect(second.lastSeen).toEqual(point(40, 29));
    expect(third).toMatchObject({ value: null, lastSeen: null, summary: null, trend: null });
  });

  it('lee otra hora cuando se mueve el cursor', () => {
    const [first, second] = compareNodes(chart, { from, to, at: to - 40 * MINUTE_MS, gapMs });
    expect(second.value).toBe(29);
    // Entre dos lecturas de Nodo 01 separadas por más del hueco no se inventa un valor.
    expect(first.value).toBeNull();
    expect(first.lastSeen).toEqual(point(60, 30));
  });
});

describe('widestGap', () => {
  it('compara el nodo más alto con el más bajo entre los que tienen dato', () => {
    const rows = [
      { label: 'Nodo 01', value: 38 },
      { label: 'Nodo 02', value: null },
      { label: 'Nodo 03', value: 21.5 },
      { label: 'Nodo 04', value: 30 },
    ];
    const gap = widestGap(rows);
    expect(gap.high.label).toBe('Nodo 01');
    expect(gap.low.label).toBe('Nodo 03');
    expect(gap.difference).toBe(16.5);
  });

  it('no compara con menos de dos nodos con dato', () => {
    expect(widestGap([{ value: 38 }, { value: null }])).toBeNull();
  });
});
