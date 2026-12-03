import { describe, expect, it } from 'vitest';

import { RAIN_EVENT_MM, hourlyBars, inputWindow, weatherInputs } from './weatherInputs';

const HOUR_MS = 3_600_000;
const TO = Date.parse('2026-11-22T12:00:00Z');
const hour = (hoursAgo, rain, et0) => ({
  hour: new Date(TO - hoursAgo * HOUR_MS).toISOString(),
  precipitation_mm: rain,
  et0_mm: et0,
});

describe('inputWindow', () => {
  it('termina en la última hora en punto y abarca 72 h', () => {
    const { fromMs, toMs } = inputWindow(TO + 25 * 60_000);
    expect(toMs).toBe(TO);
    expect((toMs - fromMs) / HOUR_MS).toBe(72);
  });
});

describe('weatherInputs', () => {
  it('suma lluvia y ET0 de 24 y 72 h y el balance como el modelo', () => {
    const hours = [hour(0, 2, 0.3), hour(23, 1, 0.2), hour(24, 5, 0.4), hour(71, 0, 0.1)];
    const inputs = weatherInputs(hours, TO);
    expect(inputs.rain24).toBe(3);
    expect(inputs.rain72).toBe(8);
    expect(inputs.et024).toBeCloseTo(0.5);
    expect(inputs.balance72).toBeCloseTo(8 - 1);
    expect(inputs.hoursStored).toBe(4);
  });

  it('cuenta las horas desde la última hora con al menos la lluvia de un evento', () => {
    const hours = [hour(2, RAIN_EVENT_MM - 0.1, 0), hour(5, RAIN_EVENT_MM, 0)];
    expect(weatherInputs(hours, TO).hoursSinceRain).toBe(5);
    expect(weatherInputs([hour(2, 0.2, 0)], TO).hoursSinceRain).toBeNull();
  });

  it('sin horas guardadas no inventa ceros', () => {
    expect(weatherInputs([], TO)).toMatchObject({ rain24: null, et024: null, balance72: null });
  });
});

describe('hourlyBars', () => {
  it('deja una barra por hora y marca las que faltan', () => {
    const { bars, maxRainMm } = hourlyBars([hour(0, 4, 0.5)], inputWindow(TO));
    expect(bars).toHaveLength(72);
    expect(bars.at(-1)).toMatchObject({ rainPct: 100, et0Pct: 100, missing: false });
    expect(bars[0].missing).toBe(true);
    expect(maxRainMm).toBe(4);
  });

  it('una llovizna no llena la barra', () => {
    const { bars } = hourlyBars([hour(0, 0.1, 0)], inputWindow(TO));
    expect(bars.at(-1).rainPct).toBeCloseTo(10);
  });
});
