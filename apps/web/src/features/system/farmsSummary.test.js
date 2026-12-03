import { describe, expect, it } from 'vitest';

import { farmsSummary } from './farmsSummary';

describe('resumen de fincas y nodos', () => {
  it('cuenta nodos y nodos en línea por finca, también la que no tiene nodos', () => {
    const farms = [{ id: 'finca-uts' }, { id: 'finca-norte' }];
    const nodes = [
      { farm_id: 'finca-uts', online: true },
      { farm_id: 'finca-uts', online: false },
    ];
    expect(farmsSummary(farms, nodes)).toEqual({
      farms: 2,
      nodes: 2,
      online: 1,
      byFarm: { 'finca-uts': { nodes: 2, online: 1 }, 'finca-norte': { nodes: 0, online: 0 } },
    });
  });
});
