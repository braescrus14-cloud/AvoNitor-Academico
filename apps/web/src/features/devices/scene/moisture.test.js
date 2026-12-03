import { describe, expect, it } from 'vitest';

import { insideFarm, moistureAt, moistureLevel } from './moisture';

const sources = [
  { x: 0, z: 0, soil: 20 },
  { x: 100, z: 0, soil: 50 },
  { x: 50, z: 50, soil: null },
];

describe('moistureAt', () => {
  it('se acerca al valor del nodo más cercano', () => {
    expect(moistureAt(1, 0, sources)).toBeLessThan(21);
    expect(moistureAt(99, 0, sources)).toBeGreaterThan(49);
  });

  it('queda a mitad de camino entre dos nodos e ignora los que no tienen dato', () => {
    expect(moistureAt(50, 0, sources)).toBeCloseTo(35);
    expect(moistureAt(0, 0, [{ x: 0, z: 0, soil: null }])).toBeNull();
  });
});

describe('escala de la capa', () => {
  it('va de seco a húmedo dentro de la escala', () => {
    expect(moistureLevel(10)).toBe(0);
    expect(moistureLevel(35)).toBeCloseTo(0.5);
    expect(moistureLevel(80)).toBe(1);
  });

  it('se desvanece fuera de la finca', () => {
    const bounds = { halfX: 100, halfZ: 100 };
    expect(insideFarm(0, 0, bounds)).toBe(1);
    expect(insideFarm(109, 0, bounds)).toBeCloseTo(0.5);
    expect(insideFarm(200, 0, bounds)).toBe(0);
  });
});
