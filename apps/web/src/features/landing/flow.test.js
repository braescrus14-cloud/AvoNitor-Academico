import { describe, expect, it } from 'vitest';

import { STEPS } from './content';
import { lengthAt, nextStep } from './flow';
import benchSvg from './flow/bench.svg?raw';

describe('nextStep', () => {
  it('recorre los pasos en orden y vuelve al primero', () => {
    expect([0, 1, 2, 3].map((index) => nextStep(index, 4))).toEqual([1, 2, 3, 0]);
  });
});

describe('lengthAt', () => {
  it('reparte el largo entre dos estaciones y se queda en la última', () => {
    const lengths = [0, 150, 300];
    expect(lengthAt(0.5, lengths)).toBe(75);
    expect(lengthAt(1.5, lengths)).toBe(225);
    expect(lengthAt(2, lengths)).toBe(300);
  });
});

describe('maqueta de «Cómo funciona»', () => {
  const geometry = JSON.parse(benchSvg.match(/data-geometry='([^']*)'/)[1]);

  it('trae una estación por paso, en orden sobre la ruta', () => {
    expect(geometry.stations).toHaveLength(STEPS.length);
    expect(geometry.lengths).toHaveLength(STEPS.length);
    expect(geometry.lengths[0]).toBe(0);
    geometry.lengths.slice(1).forEach((length, index) => {
      expect(length).toBeGreaterThan(geometry.lengths[index]);
    });
  });

  it('enciende piezas en cada estación', () => {
    STEPS.forEach((_, index) => {
      expect(benchSvg).toContain(`data-station="${index}"`);
    });
  });
});
