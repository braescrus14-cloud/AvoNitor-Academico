import { describe, expect, it } from 'vitest';

import { lightAt } from './sky';

const atHour = (hour) => new Date(2026, 9, 19, hour).getTime();

describe('lightAt', () => {
  it('pone el sol alto al mediodía y bajo el horizonte a medianoche', () => {
    expect(lightAt(atHour(12)).elevation).toBeCloseTo(1);
    expect(lightAt(atHour(0)).elevation).toBeCloseTo(-1);
    expect(lightAt(atHour(0)).sunIntensity).toBe(0);
  });

  it('reparte el cielo entre día, atardecer y noche', () => {
    for (const hour of [0, 6, 7, 12, 17, 18, 21]) {
      const { day, dusk, night } = lightAt(atHour(hour)).sky;
      expect(day + dusk + night).toBeCloseTo(1);
    }
    expect(lightAt(atHour(12)).sky.day).toBe(1);
    expect(lightAt(atHour(17)).sky.dusk).toBeGreaterThan(0);
  });

  it('de noche alumbra con la luna para que el terreno se siga leyendo', () => {
    const night = lightAt(atHour(21));
    expect(night.sunIntensity).toBe(0);
    expect(night.moonIntensity).toBeGreaterThan(0.5);
    expect(night.ambientIntensity).toBeGreaterThanOrEqual(0.6);
    expect(lightAt(atHour(12)).moonIntensity).toBe(0);
  });
});
