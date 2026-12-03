import { describe, expect, it } from 'vitest';

import { getVariable } from '@/lib/variables';

import { mergeSeries, toggleLimited } from './compare';

describe('toggleLimited', () => {
  it('suma hasta el tope y quita sin dejar la selección vacía', () => {
    expect(toggleLimited(['a'], 'b', 2)).toEqual(['a', 'b']);
    expect(toggleLimited(['a', 'b'], 'c', 2)).toEqual(['a', 'b']);
    expect(toggleLimited(['a', 'b'], 'a', 2)).toEqual(['b']);
    expect(toggleLimited(['a'], 'a', 2)).toEqual(['a']);
  });
});

describe('mergeSeries', () => {
  it('pone cada nodo en su columna y deja null donde no tiene dato', () => {
    const soil = getVariable('soil_moisture_pct');
    const rows = mergeSeries(
      [
        {
          nodeId: 'nodo-01',
          points: [
            { ts: '2026-11-22T10:00:00Z', avg: 30 },
            { ts: '2026-11-22T11:00:00Z', avg: 31 },
          ],
        },
        { nodeId: 'nodo-02', points: [{ ts: '2026-11-22T11:00:00Z', avg: 40 }] },
      ],
      soil,
    );
    expect(rows).toEqual([
      { time: Date.parse('2026-11-22T10:00:00Z'), 'nodo-01': 30, 'nodo-02': null },
      { time: Date.parse('2026-11-22T11:00:00Z'), 'nodo-01': 31, 'nodo-02': 40 },
    ]);
  });

  it('pasa la luz de fracción a % del tiempo', () => {
    const light = getVariable('light_detected');
    const [row] = mergeSeries(
      [{ nodeId: 'nodo-01', points: [{ ts: '2026-11-22T10:00:00Z', avg: 0.5 }] }],
      light,
    );
    expect(row['nodo-01']).toBe(50);
  });
});
