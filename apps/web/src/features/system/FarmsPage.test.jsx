import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { Link, MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { FARMS_PATH, newFarmLink } from '@/app/routes';

import { FarmsPage } from './FarmsPage';

const session = vi.hoisted(() => ({ role: 'admin', usersEnabled: [] }));
vi.mock('@/lib/auth/session', () => ({ getSession: () => ({ user: { role: session.role } }) }));
const idle = { mutate: vi.fn(), mutateAsync: vi.fn(), isPending: false };
vi.mock('./api', () => ({
  useCreateFarm: () => idle,
  useSetUserFarms: () => idle,
  useUsers: ({ enabled = true } = {}) => {
    session.usersEnabled.push(enabled);
    return { data: [] };
  },
}));
vi.mock('@/hooks/useFarms', () => ({
  useFarms: () => ({ data: [], isPending: false, isSuccess: true, isError: false }),
}));
vi.mock('@/hooks/useDevices', () => ({ useDevices: () => ({ data: [] }) }));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** El atajo de la barra superior, que queda fuera de la página. */
function Shortcuts() {
  return <Link {...newFarmLink}>Agregar finca</Link>;
}

describe('FarmsPage', () => {
  let container;
  let root;

  const render = (entry) =>
    act(() =>
      root.render(
        <MemoryRouter initialEntries={[entry]}>
          <Shortcuts />
          <Routes>
            <Route path={FARMS_PATH} element={<FarmsPage />} />
            <Route path="*" element={null} />
          </Routes>
        </MemoryRouter>,
      ),
    );
  const isCreating = () => container.textContent.includes('Crear finca');
  const clickAdd = () =>
    act(() =>
      container.querySelector('a').dispatchEvent(new MouseEvent('click', { bubbles: true })),
    );

  beforeEach(() => {
    session.role = 'admin';
    session.usersEnabled = [];
    container = document.createElement('div');
    root = createRoot(container);
  });
  afterEach(() => act(() => root.unmount()));

  it('llega con el alta abierta desde «Agregar finca»', () => {
    render('/');
    clickAdd();
    expect(isCreating()).toBe(true);
  });

  it('abre el alta aunque «Agregar finca» se toque estando ya en Fincas y nodos', () => {
    render(FARMS_PATH);
    expect(isCreating()).toBe(false);
    clickAdd();
    expect(isCreating()).toBe(true);
  });

  it('al técnico no le abre el alta ni le pide los usuarios', () => {
    session.role = 'technician';
    render('/');
    clickAdd();
    expect(isCreating()).toBe(false);
    expect(session.usersEnabled).not.toContain(true);
  });
});
