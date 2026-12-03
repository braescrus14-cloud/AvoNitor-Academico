import { describe, expect, it } from 'vitest';

import { countsOf, itemsOf, kitSummary, sameKit } from './kit';

const CATALOG = [{ model: 'YL-100' }, { model: 'DHT22' }, { model: 'LDR' }];

describe('kit del nodo', () => {
  it('envía solo los modelos con unidades, en el orden del catálogo', () => {
    expect(itemsOf({ LDR: 1, 'YL-100': 2, DHT22: 0 }, CATALOG)).toEqual([
      { model: 'YL-100', count: 2 },
      { model: 'LDR', count: 1 },
    ]);
  });

  it('resume el kit con la cantidad solo cuando hay más de una unidad', () => {
    expect(
      kitSummary([
        { model: 'YL-100', count: 2 },
        { model: 'DHT22', count: 1 },
      ]),
    ).toBe('YL-100 ×2 · DHT22');
  });

  it('compara kits sin importar el orden ni los modelos en cero', () => {
    const stored = countsOf([
      { model: 'DHT22', count: 1 },
      { model: 'YL-100', count: 1 },
    ]);
    expect(sameKit(stored, { 'YL-100': 1, DHT22: 1, LDR: 0 })).toBe(true);
    expect(sameKit(stored, { 'YL-100': 2, DHT22: 1 })).toBe(false);
  });
});
