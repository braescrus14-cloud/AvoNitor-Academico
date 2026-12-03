import { describe, expect, it } from 'vitest';

import { MAX_PASSWORD_CHARS, MIN_PASSWORD_CHARS } from '@/lib/passwords';

import { passwordProblem } from './passwordRules';

const VALID = { current: 'temporal-123', next: 'nueva-clave-9', confirm: 'nueva-clave-9' };

describe('passwordProblem', () => {
  it('deja enviar una contraseña nueva válida y confirmada', () => {
    expect(passwordProblem(VALID)).toBeNull();
    const shortest = 'x'.repeat(MIN_PASSWORD_CHARS);
    expect(passwordProblem({ ...VALID, next: shortest, confirm: shortest })).toBeNull();
  });

  it.each([
    ['sin la actual', { current: '' }, 'actual'],
    ['corta', { next: 'x'.repeat(MIN_PASSWORD_CHARS - 1) }, 'al menos 8'],
    ['larga', { next: 'x'.repeat(MAX_PASSWORD_CHARS + 1) }, 'hasta 128'],
    ['igual a la actual', { next: VALID.current, confirm: VALID.current }, 'distinta'],
    ['sin confirmar igual', { confirm: 'otra-clave-99' }, 'no coinciden'],
  ])('avisa si la nueva está %s', (_case, change, message) => {
    expect(passwordProblem({ ...VALID, ...change })).toContain(message);
  });
});
