import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { PlotForm } from './PlotForm';
import { PlotRow } from './PlotRow';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const PLOT = { name: 'Lote norte', area_ha: 1.5, variety: 'Hass' };

describe('PlotForm y PlotRow', () => {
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
  const button = (text) =>
    [...container.querySelectorAll('button')].find(
      (item) => item.textContent === text || item.getAttribute('aria-label') === text,
    );

  it('al editar envía solo lo que cambió, con coma decimal en el área', () => {
    const onSave = vi.fn();
    act(() =>
      root.render(<PlotForm plot={PLOT} onSave={onSave} onCancel={vi.fn()} isPending={false} />),
    );
    expect(submit().textContent).toBe('Guardar cambios');
    expect(submit().disabled).toBe(true);
    expect(container.textContent).toContain('Otra variedad se guarda como resiembra');
    type('Nombre del lote', ' Lote del pozo ');
    type('Área (ha), opcional', '2,25');
    act(() => submit().click());
    expect(onSave).toHaveBeenCalledWith({ name: 'Lote del pozo', area_ha: 2.25 });
  });

  it('un área o una variedad borradas no se envían: la API no las borra', () => {
    const onSave = vi.fn();
    act(() =>
      root.render(<PlotForm plot={PLOT} onSave={onSave} onCancel={vi.fn()} isPending={false} />),
    );
    type('Área (ha), opcional', '');
    type('Variedad, opcional', '');
    expect(submit().disabled).toBe(true);
    type('Variedad, opcional', 'Lorena');
    act(() => submit().click());
    expect(onSave).toHaveBeenCalledWith({ variety: 'Lorena' });
  });

  it('borrar un lote pide confirmar en la misma fila', () => {
    const onDelete = vi.fn();
    act(() =>
      root.render(
        <ul>
          <PlotRow
            plot={PLOT}
            nodes={[]}
            editing={null}
            canEditPlot
            onEditPlot={vi.fn()}
            onEditNode={vi.fn()}
            onDelete={onDelete}
            deleting={false}
          />
        </ul>,
      ),
    );
    expect(container.textContent).toContain('Hass · 1,5 ha');
    act(() => button('Borrar Lote norte').click());
    expect(container.textContent).toContain('¿Borrar Lote norte y sus cultivos?');
    act(() => button('Cancelar').click());
    expect(onDelete).not.toHaveBeenCalled();
    act(() => button('Borrar Lote norte').click());
    act(() => button('Borrar').click());
    expect(onDelete).toHaveBeenCalledTimes(1);
  });

  it('al técnico de mantenimiento no le ofrece editar ni borrar el lote', () => {
    act(() =>
      root.render(
        <ul>
          <PlotRow
            plot={PLOT}
            nodes={[]}
            editing={null}
            canEditPlot={false}
            onEditPlot={vi.fn()}
            onEditNode={vi.fn()}
            onDelete={vi.fn()}
            deleting={false}
          />
        </ul>,
      ),
    );
    expect(container.textContent).toContain('Lote norte');
    expect(button('Editar Lote norte')).toBeUndefined();
    expect(button('Borrar Lote norte')).toBeUndefined();
  });

  it('las acciones del lote y de sus nodos dicen qué hacen, no solo un ícono', () => {
    act(() =>
      root.render(
        <MemoryRouter>
          <ul>
            <PlotRow
              farmId="finca-1"
              plot={PLOT}
              nodes={[{ node_id: 'nodo-01', name: 'Nodo 01', online: true }]}
              editing={null}
              canEditPlot
              onEditPlot={vi.fn()}
              onEditNode={vi.fn()}
              onDelete={vi.fn()}
              deleting={false}
            />
          </ul>
        </MemoryRouter>,
      ),
    );
    const actions = [...container.querySelectorAll('.node-chip__edit')].map((action) => [
      action.textContent.trim(),
      action.getAttribute('aria-label'),
    ]);
    expect(actions).toEqual([
      ['Editar', 'Editar Lote norte'],
      ['Borrar', 'Borrar Lote norte'],
      ['Editar', 'Editar Nodo 01 (nodo-01)'],
      ['Conectar', 'Conectar Nodo 01 (nodo-01)'],
    ]);
  });
});
