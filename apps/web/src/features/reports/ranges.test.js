import { describe, expect, it } from 'vitest';

import { shareOf, sharedScale } from './ranges';

describe('sharedScale', () => {
  it('cubre el menor mínimo y el mayor máximo con margen, dentro del rango posible', () => {
    expect(
      sharedScale(
        [
          { min: 20, max: 30 },
          { min: 25, max: 40 },
        ],
        [-20, 60],
      ),
    ).toEqual([18, 42]);
    expect(sharedScale([{ min: 1, max: 99 }], [0, 100])).toEqual([0, 100]);
  });

  it('abre un rango de cero y usa el rango posible si no hay datos', () => {
    expect(sharedScale([{ min: 5, max: 5 }], [0, 14])).toEqual([4.9, 5.1]);
    expect(sharedScale([{ min: null, max: null }], [0, 14])).toEqual([0, 14]);
  });
});

describe('shareOf', () => {
  it('da el porcentaje y null sin total', () => {
    expect(shareOf(5, 20)).toBe(25);
    expect(shareOf(0, 0)).toBeNull();
  });
});
