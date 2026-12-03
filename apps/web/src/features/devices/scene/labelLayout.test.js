import { describe, expect, it } from 'vitest';

import { MAX_LIFT, labelLifts } from './labelLayout';

const label = (left, top, width = 140) => ({ left, top, width, height: 30 });

describe('labelLifts', () => {
  it('deja quietas las etiquetas que no se tocan', () => {
    expect(labelLifts([label(0, 100), label(200, 100)])).toEqual([0, 0]);
  });

  it('sube la de atrás cuando dos se tapan, y deja quieta la de adelante', () => {
    // nodo-01 y nodo-02 del mapa: la segunda está un poco más abajo y tapa a la primera.
    expect(labelLifts([label(30, 180), label(150, 186)])).toEqual([1, 0]);
  });

  it('apila tres etiquetas juntas sin pasar del máximo', () => {
    const lifts = labelLifts([label(0, 100), label(10, 102), label(20, 104), label(30, 106)]);
    expect([...lifts].sort()).toEqual([0, 1, 2, 3]);
    expect(Math.max(...labelLifts(Array.from({ length: 6 }, () => label(0, 100))))).toBe(MAX_LIFT);
  });
});
