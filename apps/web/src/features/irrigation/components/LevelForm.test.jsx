import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { LevelForm } from './LevelForm';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** Escribe en el campo como lo haría el usuario (React escucha `input`). */
function type(input, value) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  act(() => {
    setter.call(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
}

describe('LevelForm', () => {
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

  it('no deja registrar más agua de la que cabe en la fuente', () => {
    const onSubmit = vi.fn();
    act(() => root.render(<LevelForm capacityL={1000} isPending={false} onSubmit={onSubmit} />));
    const input = container.querySelector('input');
    const button = container.querySelector('button');
    type(input, '1500');
    expect(button.disabled).toBe(true);
    type(input, '800');
    expect(button.disabled).toBe(false);
    act(() => container.querySelector('form').requestSubmit());
    expect(onSubmit).toHaveBeenCalledWith(expect.objectContaining({ level_l: 800 }));
    expect(input.value).toBe('');
  });
});
