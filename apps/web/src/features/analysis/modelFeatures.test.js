import { describe, expect, it } from 'vitest';

import { describeModelFeatures } from './modelFeatures';

describe('describeModelFeatures', () => {
  it('nombra las variables medidas y del clima, y cuenta las calculadas', () => {
    const result = describeModelFeatures([
      'soil_moisture_pct',
      'light_detected',
      'precipitation_mm',
      'et0_24h_mm',
      'hour_sin',
    ]);
    expect(result.labels).toEqual(['Humedad del suelo', 'Luz', 'Lluvia de las últimas 24 h']);
    expect(result.derived).toBe(2);
  });

  it('no deja nombres vacíos aunque ninguna variable sea conocida', () => {
    expect(describeModelFeatures(['et0_24h_mm'])).toEqual({ labels: [], derived: 1 });
  });
});
