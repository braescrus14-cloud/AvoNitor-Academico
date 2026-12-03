import { describe, expect, it } from 'vitest';

import { datasetPath } from './dataset';

describe('datasetPath', () => {
  it('baja el periodo a horas en punto UTC, como las pide la API', () => {
    const path = datasetPath('nodo-01', {
      from: '2026-11-20T05:41:12.345Z',
      to: '2026-11-21T04:59:59.000Z',
    });
    const query = new URL(path, 'http://api').searchParams;
    expect(new URL(path, 'http://api').pathname).toBe('/datasets/irrigation');
    expect(query.get('node_id')).toBe('nodo-01');
    expect(query.get('from')).toBe('2026-11-20T05:00:00Z');
    expect(query.get('to')).toBe('2026-11-21T04:00:00Z');
  });
});
