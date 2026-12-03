import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { FarmMenu } from './FarmMenu';

const state = vi.hoisted(() => ({ farm: null, farms: [] }));
vi.mock('@/hooks/useCurrentFarm', () => ({
  useCurrentFarm: () => ({ farm: state.farm, farms: state.farms, isReady: true }),
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const UTS = { id: 'finca-uts', name: 'Finca UTS', municipality: 'Piedecuesta' };
const SUR = { id: 'finca-sur', name: 'Finca Sur', municipality: 'Lebrija' };

describe('FarmMenu', () => {
  let container;
  let root;

  const render = (isAdmin) =>
    act(() =>
      root.render(
        <MemoryRouter>
          <FarmMenu isAdmin={isAdmin} />
        </MemoryRouter>,
      ),
    );
  const links = () => [...container.querySelectorAll('a')].map((link) => link.textContent.trim());

  beforeEach(() => {
    container = document.createElement('div');
    root = createRoot(container);
  });
  afterEach(() => act(() => root.unmount()));

  it('el administrador puede agregar una finca aunque solo exista una', () => {
    state.farm = UTS;
    state.farms = [UTS];
    render(true);
    expect(container.textContent).toContain('Finca UTS');
    expect(links()).toEqual(['Agregar finca', 'Asignar fincas a agricultores']);
  });

  it('un agricultor con varias fincas puede cambiar, pero no agregar ni asignar', () => {
    state.farm = UTS;
    state.farms = [UTS, SUR];
    render(false);
    expect(container.textContent).toContain('Cambiar de finca');
    expect(container.textContent).toContain('Finca Sur');
    expect(links()).toEqual([]);
  });

  it('un agricultor con una sola finca solo ve su nombre, sin menú', () => {
    state.farm = UTS;
    state.farms = [UTS];
    render(false);
    expect(container.textContent).toContain('Finca UTS');
    expect(container.querySelector('details')).toBeNull();
  });
});
