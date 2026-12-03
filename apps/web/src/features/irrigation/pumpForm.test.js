import { describe, expect, it } from 'vitest';

import { initialPumpValues, pumpFormErrors, pumpPayload } from './pumpForm';

describe('formulario de bomba', () => {
  it('un alta arranca como pozo y con el nodo que se ve', () => {
    expect(initialPumpValues(undefined, 'nodo-01')).toMatchObject({
      sourceKind: 'well',
      nodeIds: ['nodo-01'],
    });
  });

  it('la red no envía capacidad aunque quede escrita', () => {
    const values = {
      name: ' Bomba red ',
      sourceKind: 'network',
      capacityL: '500',
      flowLpm: '20',
      nodeIds: [],
    };
    expect(pumpPayload(values, true)).toEqual({
      name: 'Bomba red',
      source_kind: 'network',
      source_capacity_l: null,
      max_flow_lpm: 20,
      node_ids: [],
    });
  });

  it('un cambio no envía el tipo de fuente y deja vacío lo que se borró', () => {
    const pump = {
      name: 'Pozo 1',
      source_kind: 'well',
      source_capacity_l: 8000,
      max_flow_lpm: null,
      node_ids: ['nodo-01'],
    };
    const values = { ...initialPumpValues(pump), capacityL: '' };
    expect(pumpPayload(values, false)).toEqual({
      name: 'Pozo 1',
      source_capacity_l: null,
      max_flow_lpm: null,
      node_ids: ['nodo-01'],
    });
  });

  it('avisa el nombre vacío y los números que no son positivos', () => {
    expect(pumpFormErrors({ name: ' ', capacityL: '0', flowLpm: '12' })).toEqual({
      name: 'Escriba un nombre.',
      capacityL: 'Debe ser mayor que 0.',
    });
  });
});

it('la red no se frena por una capacidad que ya no se ve', () => {
  const values = { name: 'Red', sourceKind: 'network', capacityL: '-5', flowLpm: '' };
  expect(pumpFormErrors(values)).toEqual({});
});
