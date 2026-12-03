import { describe, expect, it } from 'vitest';

import { MOISTURE_SCALE_PCT } from './moisture';
import { RAIN_FULL_MM_H, drynessLevel, rainAt, rainLevel } from './weather';

const at = (iso) => Date.parse(iso);
const HOURS = [
  { hour: '2026-11-21T10:00:00Z', precipitation_mm: 0 },
  { hour: '2026-11-21T11:00:00Z', precipitation_mm: 2.4 },
  { hour: '2026-11-21T12:00:00Z', precipitation_mm: null },
];

describe('rainAt', () => {
  it('toma la hora que contiene el instante: la marca es el final de la hora', () => {
    expect(rainAt(HOURS, at('2026-11-21T10:30:00Z'))).toBe(2.4);
    expect(rainAt(HOURS, at('2026-11-21T11:00:00Z'))).toBe(2.4);
    expect(rainAt(HOURS, at('2026-11-21T09:15:00Z'))).toBe(0);
  });

  it('en vivo usa la última hora observada si terminó hace menos de una hora', () => {
    const hours = HOURS.slice(0, 2);
    expect(rainAt(hours, at('2026-11-21T11:40:00Z'))).toBe(2.4);
    expect(rainAt(hours, at('2026-11-21T12:30:00Z'))).toBeNull();
  });

  it('sin horas o antes de la primera no hay dato', () => {
    expect(rainAt(undefined, at('2026-11-21T10:30:00Z'))).toBeNull();
    expect(rainAt(HOURS, at('2026-11-21T08:00:00Z'))).toBeNull();
    expect(rainAt(HOURS, at('2026-11-21T11:30:00Z'))).toBeNull();
  });
});

describe('rainLevel', () => {
  it('sin lluvia no se ve nada y una llovizna ya se nota', () => {
    expect(rainLevel(null)).toBe(0);
    expect(rainLevel(0)).toBe(0);
    expect(rainLevel(0.1)).toBeGreaterThan(0.2);
  });

  it('crece con la lluvia y se completa con la lluvia fuerte', () => {
    expect(rainLevel(2)).toBeLessThan(rainLevel(5));
    expect(rainLevel(RAIN_FULL_MM_H)).toBe(1);
    expect(rainLevel(40)).toBe(1);
  });
});

describe('drynessLevel', () => {
  it('es la escala de humedad al revés y sin dato no pinta nada', () => {
    expect(drynessLevel(MOISTURE_SCALE_PCT[0])).toBe(1);
    expect(drynessLevel(MOISTURE_SCALE_PCT[1])).toBe(0);
    expect(drynessLevel(null)).toBe(0);
  });
});
