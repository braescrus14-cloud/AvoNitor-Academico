import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { UserRow } from './UserRow';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const FARMS = [
  { id: 'finca-uts', name: 'Finca UTS', municipality: 'Piedecuesta' },
  { id: 'finca-dos', name: 'Finca Dos', municipality: 'Lebrija' },
];
const LUIS = {
  id: 3,
  name: 'Luis',
  email: 'luis@example.test',
  role: 'farmer',
  status: 'active',
  last_login_at: null,
  farm_ids: ['finca-uts'],
};

describe('UserRow', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  function render(user, onSetFarms = vi.fn()) {
    act(() =>
      root.render(
        <ul>
          <UserRow
            user={user}
            farms={FARMS}
            isSelf={false}
            onDelete={vi.fn()}
            isDeleting={false}
            onSetFarms={onSetFarms}
            isSavingFarms={false}
          />
        </ul>,
      ),
    );
    return onSetFarms;
  }

  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.trim() === text);
  const checkbox = (name) =>
    [...container.querySelectorAll('.farm-picker__option')]
      .find((option) => option.textContent.includes(name))
      .querySelector('input');

  it('nombra las fincas del agricultor y las cambia en la misma fila', () => {
    const onSetFarms = render(LUIS);
    expect(container.textContent).toContain('Fincas: Finca UTS');
    act(() => button('Fincas').click());
    expect(checkbox('Finca UTS').checked).toBe(true);
    // Sin cambios no hay nada que guardar; sin ninguna, el panel quedaría vacío.
    expect(button('Guardar fincas').disabled).toBe(true);
    act(() => checkbox('Finca UTS').click());
    expect(button('Guardar fincas').disabled).toBe(true);
    act(() => checkbox('Finca Dos').click());
    act(() => button('Guardar fincas').click());
    expect(onSetFarms.mock.calls[0][0]).toEqual(['finca-dos']);
  });

  it('a un administrador no le ofrece cambiar fincas', () => {
    render({ ...LUIS, role: 'admin', farm_ids: [] });
    expect(container.textContent).toContain('Ve todas las fincas');
    expect(button('Fincas')).toBeUndefined();
  });

  it('al técnico lo nombra, dice que ve todas las fincas y no le ofrece cambiarlas', () => {
    render({ ...LUIS, role: 'technician', farm_ids: [] });
    expect(container.textContent).toContain('Técnico de mantenimiento');
    expect(container.textContent).toContain('Ve todas las fincas');
    expect(button('Fincas')).toBeUndefined();
  });
});
