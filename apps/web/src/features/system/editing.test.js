import { describe, expect, it } from 'vitest';

import { changedFields } from './editing';

describe('changedFields', () => {
  const user = { name: 'Persona', email: 'p@example.test', role: 'farmer', farm_ids: ['a', 'b'] };

  it('devuelve solo lo que cambió, con los textos recortados', () => {
    expect(
      changedFields(user, { name: ' Otra persona ', email: 'p@example.test', role: 'farmer' }),
    ).toEqual({ name: 'Otra persona' });
  });

  it('no cuenta como cambio el mismo texto con espacios ni la misma lista en otro orden', () => {
    expect(changedFields(user, { name: 'Persona ', farm_ids: ['b', 'a'] })).toEqual({});
    expect(changedFields(user, { farm_ids: ['a'] })).toEqual({ farm_ids: ['a'] });
  });

  it('compara números de las coordenadas', () => {
    expect(changedFields({ latitude: 7.1 }, { latitude: 7.1 })).toEqual({});
    expect(changedFields({ latitude: 7.1 }, { latitude: 7.2 })).toEqual({ latitude: 7.2 });
  });
});
