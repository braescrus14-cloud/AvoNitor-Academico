import { describe, expect, it } from 'vitest';

import { handWateringPayload, irrigationLog, validateHandWatering } from './handWatering';

const NOW = new Date('2026-11-25T15:00:00Z');
const FORM = { wateredAt: '2026-11-25T12:30:00Z', minutes: '', liters: '', notes: '' };

describe('validateHandWatering', () => {
  it('acepta un riego sin minutos ni litros', () => {
    expect(validateHandWatering(FORM, NOW)).toEqual({});
  });

  it('rechaza la fecha futura y los valores fuera de rango', () => {
    const errors = validateHandWatering(
      {
        wateredAt: '2026-11-25T16:00:00Z',
        minutes: '1.5',
        liters: '0',
        notes: 'x'.repeat(201),
      },
      NOW,
    );
    expect(Object.keys(errors).sort()).toEqual(['liters', 'minutes', 'notes', 'wateredAt']);
    expect(validateHandWatering({ ...FORM, minutes: '241' }, NOW)).toHaveProperty('minutes');
    expect(validateHandWatering({ ...FORM, liters: '1000.1' }, NOW)).toHaveProperty('liters');
  });
});

describe('handWateringPayload', () => {
  it('envía null en lo que no se escribió y redondea los litros a un decimal', () => {
    expect(handWateringPayload('nodo-01', { ...FORM, liters: '12.34', notes: '  ' })).toEqual({
      node_id: 'nodo-01',
      watered_at: '2026-11-25T12:30:00.000Z',
      duration_min: null,
      water_l: 12.3,
      notes: null,
    });
  });
});

describe('irrigationLog', () => {
  it('mezcla órdenes y riegos a mano, el más reciente arriba', () => {
    const log = irrigationLog(
      [{ command_id: 'c1', issued_at: '2026-11-25T10:00:00Z' }],
      [{ id: 1, watered_at: '2026-11-25T12:30:00Z' }],
    );
    expect(log.map((entry) => entry.kind)).toEqual(['hand', 'command']);
  });
});
