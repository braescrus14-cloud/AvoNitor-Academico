import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';

import { UsersPage } from './UsersPage';

const idle = { mutate: () => {}, isPending: false };
vi.mock('@/hooks/useFarms', () => ({
  useFarms: () => ({ data: [{ id: 'finca-uts', name: 'Finca UTS', municipality: 'Piedecuesta' }] }),
}));
vi.mock('./api', () => ({
  useUsers: () => ({
    isSuccess: true,
    data: [
      {
        id: 7,
        name: 'Luis',
        email: 'luis@example.test',
        role: 'farmer',
        status: 'active',
        last_login_at: null,
        farm_ids: ['finca-uts'],
      },
    ],
  }),
  useCreateUser: () => idle,
  useDeleteUser: () => idle,
  useSetUserFarms: () => idle,
  useUpdateUser: () => idle,
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

it('la lista con búsqueda conserva el cambio de fincas de cada agricultor', () => {
  const container = document.createElement('div');
  const root = createRoot(container);
  act(() => root.render(<UsersPage />));
  expect(container.textContent).toContain('Fincas: Finca UTS');
  const edit = [...container.querySelectorAll('button')].find((b) => b.textContent === 'Fincas');
  act(() => edit.click());
  expect(container.textContent).toContain('Guardar fincas');
  act(() => root.unmount());
});

it('«Editar» abre el nombre y el correo del usuario en su fila', () => {
  const container = document.createElement('div');
  const root = createRoot(container);
  act(() => root.render(<UsersPage />));
  const edit = [...container.querySelectorAll('button')].find((b) => b.textContent === 'Editar');
  act(() => edit.click());
  const inputs = [...container.querySelectorAll('.user-row__editor input')];
  expect(inputs.map((input) => input.value)).toEqual(['Luis', 'luis@example.test']);
  // Sin cambios no hay nada que guardar.
  const save = [...container.querySelectorAll('button')].find(
    (b) => b.textContent === 'Guardar cambios',
  );
  expect(save.disabled).toBe(true);
  act(() => root.unmount());
});
