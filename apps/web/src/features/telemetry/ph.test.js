import { describe, expect, it } from 'vitest';

import { phByNode } from './ph';

describe('phByNode', () => {
  it('toma el último y el anterior de cada nodo y los cuenta', () => {
    const readings = [
      { id: 3, node_id: 'nodo-01', value: 6.4 },
      { id: 2, node_id: 'nodo-02', value: 5.8 },
      { id: 1, node_id: 'nodo-01', value: 6.1 },
      { id: 0, node_id: 'nodo-01', value: 6.0 },
    ];
    const summary = phByNode(readings);
    expect(summary['nodo-01']).toMatchObject({ latest: { id: 3 }, previous: { id: 1 }, count: 3 });
    expect(summary['nodo-02']).toMatchObject({ latest: { id: 2 }, previous: null, count: 1 });
  });

  it('sin registros no hay nodos', () => {
    expect(phByNode()).toEqual({});
  });
});
