import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { UserForm } from './UserForm';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const UTS = { id: 'finca-uts', name: 'Finca UTS', municipality: 'Piedecuesta' };
const DOS = { id: 'finca-dos', name: 'Finca Dos', municipality: 'Lebrija' };

describe('UserForm', () => {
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

  function render(farms, onCreate = vi.fn()) {
    act(() => root.render(<UserForm onCreate={onCreate} isPending={false} farms={farms} />));
    return onCreate;
  }

  // React escucha `input` y lee el valor con el setter nativo, no con la propiedad asignada.
  function type(label, value) {
    const input = [...container.querySelectorAll('.field')]
      .find((field) => field.querySelector('.field__label').textContent === label)
      .querySelector('input');
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    act(() => {
      setter.call(input, value);
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
  }

  function fillRequired() {
    type('Nombre completo', 'Eva');
    type('Correo', 'eva@example.test');
    type('Contraseña temporal', 'temporal-123');
  }

  const submit = () => container.querySelector('button[type="submit"]');
  const click = (element) => act(() => element.click());
  const checkbox = (name) =>
    [...container.querySelectorAll('.farm-picker__option')]
      .find((option) => option.textContent.includes(name))
      .querySelector('input');

  it('con una sola finca la marca y la envía con el agricultor', () => {
    const onCreate = render([UTS]);
    fillRequired();
    expect(checkbox('Finca UTS').checked).toBe(true);
    click(submit());
    expect(onCreate.mock.calls[0][0]).toMatchObject({ role: 'farmer', farm_ids: ['finca-uts'] });
  });

  it('con varias fincas no deja crear al agricultor hasta marcar una', () => {
    const onCreate = render([UTS, DOS]);
    fillRequired();
    expect(submit().disabled).toBe(true);
    click(checkbox('Finca Dos'));
    expect(submit().disabled).toBe(false);
    click(submit());
    expect(onCreate.mock.calls[0][0].farm_ids).toEqual(['finca-dos']);
  });

  it('a un administrador no le pide ni le envía fincas', () => {
    const onCreate = render([UTS, DOS]);
    fillRequired();
    const admin = [...container.querySelectorAll('[role="radio"], button')].find(
      (button) => button.textContent.trim() === 'Administrador del sistema',
    );
    click(admin);
    expect(container.querySelector('.farm-picker')).toBeNull();
    click(submit());
    expect(onCreate.mock.calls[0][0]).toMatchObject({ role: 'admin', farm_ids: [] });
  });

  it('a un técnico de mantenimiento tampoco le pide ni le envía fincas', () => {
    const onCreate = render([UTS, DOS]);
    fillRequired();
    const technician = [...container.querySelectorAll('[role="radio"]')].find(
      (button) => button.textContent.trim() === 'Técnico de mantenimiento',
    );
    click(technician);
    expect(container.querySelector('.farm-picker')).toBeNull();
    click(submit());
    expect(onCreate.mock.calls[0][0]).toMatchObject({ role: 'technician', farm_ids: [] });
  });
});
