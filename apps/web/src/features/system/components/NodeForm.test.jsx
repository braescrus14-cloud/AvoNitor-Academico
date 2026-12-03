import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { NodeForm } from './NodeForm';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const PLOTS = [{ name: 'Lote norte' }, { name: 'Lote sur' }];

describe('NodeForm', () => {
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

  function render(onCreate = vi.fn()) {
    act(() =>
      root.render(
        <NodeForm plots={PLOTS} onCreate={onCreate} onCancel={vi.fn()} isPending={false} />,
      ),
    );
    return onCreate;
  }

  // React lee el valor con el setter nativo, no con la propiedad asignada.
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

  const submit = () => container.querySelector('button[type="submit"]');

  it('envía el nodo en el primer lote, con coma decimal en las coordenadas', () => {
    const onCreate = render();
    type('Identificador', 'nodo-07');
    type('Nombre', ' Nodo 07 ');
    type('Latitud, opcional', '7,08');
    type('Longitud, opcional', '-73,05');
    act(() => submit().click());
    expect(onCreate).toHaveBeenCalledWith({
      plot: 'Lote norte',
      node_id: 'nodo-07',
      name: 'Nodo 07',
      latitude: 7.08,
      longitude: -73.05,
    });
  });

  it('no deja enviar un identificador inválido ni una sola coordenada', () => {
    render();
    type('Identificador', 'Nodo 7');
    type('Nombre', 'Nodo 07');
    expect(container.textContent).toContain('Use minúsculas, números y guiones.');
    expect(submit().disabled).toBe(true);
    type('Identificador', 'nodo-07');
    type('Latitud, opcional', '7,08');
    expect(container.textContent).toContain('Escriba la latitud y la longitud, o ninguna.');
    expect(submit().disabled).toBe(true);
  });

  it('al editar deja fijo el identificador y envía solo lo que cambió', () => {
    const onSave = vi.fn();
    const node = {
      node_id: 'nodo-01',
      name: 'Nodo 01',
      lot: 'Lote norte',
      latitude: 7.08,
      longitude: -73.05,
    };
    act(() =>
      root.render(
        <NodeForm plots={PLOTS} node={node} onSave={onSave} onCancel={vi.fn()} isPending={false} />,
      ),
    );
    expect(container.textContent).toContain('Identificador nodo-01: no se cambia');
    expect(submit().textContent).toBe('Guardar cambios');
    // Sin cambios no hay nada que guardar.
    expect(submit().disabled).toBe(true);
    type('Nombre', 'Nodo del pozo ');
    const southLot = [...container.querySelectorAll('[role="radio"]')].find(
      (button) => button.textContent === 'Lote sur',
    );
    act(() => southLot.click());
    act(() => submit().click());
    expect(onSave).toHaveBeenCalledWith({ plot: 'Lote sur', name: 'Nodo del pozo' });
  });

  it('al corregir solo la latitud envía también la longitud, que la API pide junta', () => {
    const onSave = vi.fn();
    const node = {
      node_id: 'nodo-01',
      name: 'Nodo 01',
      lot: 'Lote norte',
      latitude: 7.08,
      longitude: -73.05,
    };
    act(() =>
      root.render(
        <NodeForm plots={PLOTS} node={node} onSave={onSave} onCancel={vi.fn()} isPending={false} />,
      ),
    );
    type('Latitud, opcional', '7,09');
    act(() => submit().click());
    expect(onSave).toHaveBeenCalledWith({ latitude: 7.09, longitude: -73.05 });
  });
});
