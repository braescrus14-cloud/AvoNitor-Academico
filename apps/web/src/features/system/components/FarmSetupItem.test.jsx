import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { FarmSetupItem } from './FarmSetupItem';

const idle = { mutate: () => {}, isPending: false };
vi.mock('../api', () => ({
  useFarmPlots: () => ({
    isSuccess: true,
    data: [{ name: 'Lote norte', area_ha: null, variety: 'Hass' }],
  }),
  useCreateNode: () => idle,
  useCreatePlot: () => idle,
  useDeletePlot: () => idle,
  useUpdateFarm: () => idle,
  useUpdateNode: () => idle,
  useUpdatePlot: () => idle,
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const FARM = {
  id: 'finca-uts',
  name: 'Finca UTS',
  municipality: 'Piedecuesta',
  latitude: 7.08,
  longitude: -73.05,
};
const NODE = {
  node_id: 'nodo-01',
  name: 'nodo-01',
  lot: 'Lote norte',
  online: true,
  latitude: null,
  longitude: null,
};

describe('FarmSetupItem', () => {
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

  function render(canManageFarms) {
    act(() =>
      root.render(
        <MemoryRouter>
          <ul>
            <FarmSetupItem
              farm={FARM}
              nodes={[NODE]}
              counts={{ nodes: 1, online: 1 }}
              canManageFarms={canManageFarms}
            />
          </ul>
        </MemoryRouter>,
      ),
    );
  }

  const button = (text) =>
    [...container.querySelectorAll('button')].find(
      (item) => item.textContent.trim() === text || item.getAttribute('aria-label') === text,
    );

  it('el administrador edita la finca, sus lotes y sus nodos', () => {
    render(true);
    for (const action of ['Editar finca', 'Agregar lote', 'Agregar nodo', 'Editar Lote norte']) {
      expect(button(action)).toBeDefined();
    }
  });

  it('el técnico de mantenimiento solo registra y edita nodos', () => {
    render(false);
    expect(button('Editar finca')).toBeUndefined();
    expect(button('Agregar lote')).toBeUndefined();
    expect(button('Editar Lote norte')).toBeUndefined();
    expect(button('Borrar Lote norte')).toBeUndefined();
    expect(button('Agregar nodo').disabled).toBe(false);
    act(() => button('Editar nodo-01').click());
    expect(container.querySelector('form')).not.toBeNull();
  });
});
