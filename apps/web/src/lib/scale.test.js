import { describe, expect, it } from 'vitest';

import { toScalePct } from './scale';

describe('toScalePct', () => {
  it('ubica el valor dentro del rango del contrato', () => {
    expect(toScalePct(20, [-20, 60])).toBe(50);
  });

  it('recorta los valores fuera de rango para no desbordar la barra', () => {
    expect(toScalePct(130000, [0, 120000])).toBe(100);
    expect(toScalePct(-5, [0, 100])).toBe(0);
  });

  it('devuelve null sin valor para no dibujar un cero falso', () => {
    expect(toScalePct(null, [0, 100])).toBeNull();
  });
});
