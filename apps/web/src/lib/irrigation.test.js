import { describe, expect, it } from 'vitest';

import { commandDisplay } from './irrigation';

describe('commandDisplay', () => {
  it('un riego apagado a mano no sigue «En curso» aunque su último ack sea accepted', () => {
    expect(commandDisplay({ status: 'accepted', end_reason: 'stopped_by_user' }).label).toBe(
      'Apagado',
    );
    expect(commandDisplay({ status: 'accepted', end_reason: null }).label).toBe('En curso');
  });

  it('una orden vencida sin ack no sigue «Enviando»', () => {
    expect(commandDisplay({ status: 'pending', end_reason: 'expired' }).label).toBe(
      'Sin respuesta del nodo',
    );
  });

  it('completed y rejected los dice el estado del ack', () => {
    expect(commandDisplay({ status: 'completed', end_reason: 'completed' }).label).toBe(
      'Completado',
    );
    expect(commandDisplay({ status: 'rejected', end_reason: 'rejected' }).label).toBe('Rechazado');
    expect(commandDisplay({ status: 'completed' }).label).toBe('Completado');
  });
});
