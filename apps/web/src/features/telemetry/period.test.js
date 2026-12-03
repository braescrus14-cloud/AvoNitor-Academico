import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { LIVE_PRESET, rangeFromPreset } from './period';

const NOW = new Date('2026-10-07T14:30:00Z');
const HOUR_MS = 3_600_000;

describe('rangeFromPreset', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(NOW);
  });

  afterEach(() => vi.useRealTimers());

  it.each([
    ['24h', 24],
    ['7d', 7 * 24],
    ['30d', 30 * 24],
  ])('%s termina ahora y cubre %i horas hacia atrás', (preset, hours) => {
    const { from, to } = rangeFromPreset(preset);
    expect(to).toBe(NOW.toISOString());
    expect(new Date(to) - new Date(from)).toBe(hours * HOUR_MS);
  });

  it.each([LIVE_PRESET, 'custom', 'inexistente'])(
    'rechaza «%s», que no tiene un rango fijo',
    (preset) => {
      expect(() => rangeFromPreset(preset)).toThrow(RangeError);
    },
  );
});
