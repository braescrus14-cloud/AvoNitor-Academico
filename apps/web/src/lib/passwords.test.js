import { describe, expect, it } from 'vitest';

import {
  MIN_PASSWORD_CHARS,
  TEMPORARY_PASSWORD_CHARS,
  generateTemporaryPassword,
} from './passwords';

describe('generateTemporaryPassword', () => {
  it('cumple el mínimo de la API y no usa caracteres que se confunden', () => {
    const password = generateTemporaryPassword();
    expect(password).toHaveLength(TEMPORARY_PASSWORD_CHARS);
    expect(password.length).toBeGreaterThanOrEqual(MIN_PASSWORD_CHARS);
    expect(password).not.toMatch(/[0O1lI]/);
  });

  it('no repite la misma contraseña', () => {
    const passwords = new Set(Array.from({ length: 50 }, () => generateTemporaryPassword()));
    expect(passwords.size).toBe(50);
  });
});
