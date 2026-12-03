import { describe, expect, it } from 'vitest';

import { filterUsers, userSummary } from './users';

const USERS = [
  {
    name: 'Administración de prueba',
    email: 'admin@example.test',
    role: 'admin',
    status: 'active',
  },
  {
    name: 'Agricultor de prueba',
    email: 'agricultor@example.test',
    role: 'farmer',
    status: 'active',
  },
  { name: 'Técnica de campo', email: 'tecnica@example.test', role: 'farmer', status: 'invited' },
  {
    name: 'Mantenimiento de prueba',
    email: 'mantenimiento@example.test',
    role: 'technician',
    status: 'active',
  },
];

describe('usuarios', () => {
  it('cuenta los tipos de cuenta y las contraseñas temporales pendientes', () => {
    expect(userSummary(USERS)).toEqual({
      total: 4,
      admins: 1,
      farmers: 2,
      technicians: 1,
      pending: 1,
    });
  });

  it('busca por nombre o correo sin importar tildes ni mayúsculas', () => {
    expect(filterUsers(USERS, { query: 'TECNICA', role: 'all' }).map((u) => u.email)).toEqual([
      'tecnica@example.test',
    ]);
    expect(filterUsers(USERS, { query: 'administracion', role: 'all' })).toHaveLength(1);
  });

  it('filtra por tipo de cuenta junto con la búsqueda', () => {
    expect(filterUsers(USERS, { query: 'prueba', role: 'farmer' }).map((u) => u.role)).toEqual([
      'farmer',
    ]);
    expect(filterUsers(USERS, { query: '', role: 'admin' })).toHaveLength(1);
    expect(filterUsers(USERS, { query: '', role: 'technician' }).map((u) => u.email)).toEqual([
      'mantenimiento@example.test',
    ]);
  });
});
