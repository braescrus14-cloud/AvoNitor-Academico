import { describe, expect, it } from 'vitest';

import { barHeights, pumpOfNode } from './water';

describe('pumpOfNode', () => {
  const pumps = [
    { id: 'a', node_ids: ['nodo-01'] },
    { id: 'b', node_ids: ['nodo-02', 'nodo-03'] },
  ];

  it('da la bomba que riega el nodo', () => {
    expect(pumpOfNode(pumps, 'nodo-03').id).toBe('b');
  });

  it('un nodo sin bomba, o sin bombas cargadas, no tiene ninguna', () => {
    expect(pumpOfNode(pumps, 'nodo-09')).toBeNull();
    expect(pumpOfNode(undefined, 'nodo-01')).toBeNull();
  });
});

describe('barHeights', () => {
  it('mide cada día contra el de más litros', () => {
    expect(barHeights([{ water_l: 10 }, { water_l: 40 }, { water_l: 0 }])).toEqual([0.25, 1, 0]);
  });

  it('sin riego en el periodo no divide por cero', () => {
    expect(barHeights([{ water_l: 0 }, { water_l: 0 }])).toEqual([0, 0]);
  });
});
