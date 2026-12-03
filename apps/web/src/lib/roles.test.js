import { describe, expect, it } from 'vitest';

import { ROLE_DISPLAY, canMaintainNodes, isSystemAdmin, seesAllFarms } from './roles';

describe('isSystemAdmin', () => {
  it.each([
    [undefined, false],
    [{}, false],
    [{ role: 'farmer' }, false],
    [{ role: 'ADMIN' }, false],
    [{ role: 'admin' }, true],
    [{ role: 'technician' }, false],
  ])('para %o responde %s', (user, expected) => {
    expect(isSystemAdmin(user)).toBe(expected);
  });
});

describe('canMaintainNodes', () => {
  it.each([
    [undefined, false],
    [{ role: 'farmer' }, false],
    [{ role: 'admin' }, true],
    [{ role: 'technician' }, true],
  ])('para %o responde %s', (user, expected) => {
    expect(canMaintainNodes(user)).toBe(expected);
  });
});

describe('seesAllFarms', () => {
  it('el administrador y el técnico ven todas; al agricultor se le asignan', () => {
    expect(['admin', 'technician', 'farmer'].map(seesAllFarms)).toEqual([true, true, false]);
  });

  it('el técnico se nombra en pantalla', () => {
    expect(ROLE_DISPLAY.technician.label).toBe('Técnico de mantenimiento');
  });
});
