import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { LegacyDetailRedirect } from '@/app/LegacyDetailRedirect';
import { NODE_DETAIL_PATH, nodeDetailLink } from '@/app/routes';
import { useDevices } from '@/hooks/useDevices';

import { NodeDetailPage } from './NodeDetailPage';

vi.mock('@/hooks/useDevices', () => ({ useDevices: vi.fn() }));
vi.mock('@/hooks/useFarmTimeline', () => ({
  useFarmTimeline: () => ({ nodes: [], series: {}, from: 0, to: 1 }),
}));
vi.mock('@/components/ui/TrendCard', () => ({ TrendCard: () => null }));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const DEVICE = {
  node_id: 'nodo-01',
  name: 'nodo-01',
  lot: 'Lote 1',
  online: true,
  last_seen_at: new Date().toISOString(),
  rssi_dbm: -60,
  firmware_version: '0.1.0',
  valve_open: true,
  latest_reading: { soil_moisture_pct: 40, stale: false, sensors: {} },
};

describe('NodeDetailPage', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    vi.mocked(useDevices).mockReturnValue({ isPending: false, isError: false, data: [DEVICE] });
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  /** La dirección que queda en la barra, para comprobar que no lleva el identificador. */
  function Address() {
    return <output data-path={useLocation().pathname} />;
  }

  const render = (entry) =>
    act(() =>
      root.render(
        <MemoryRouter initialEntries={[entry]}>
          <Routes>
            <Route path="/finca/nodos/:nodeId" element={<LegacyDetailRedirect kind="node" />} />
            <Route
              path={NODE_DETAIL_PATH}
              element={
                <>
                  <NodeDetailPage />
                  <Address />
                </>
              }
            />
          </Routes>
        </MemoryRouter>,
      ),
    );
  const renderAt = (nodeId) => {
    const { to, state } = nodeDetailLink(nodeId);
    render({ pathname: to, state });
  };
  const address = () => container.querySelector('output').dataset.path;

  it('un nodo que no está en la finca dice que no se encontró', () => {
    renderAt('nodo-de-otra-finca');
    expect(container.textContent).toContain('No se encontró este nodo');
    expect(container.querySelector('.node-kit')).toBeNull();
  });

  it('la dirección no lleva el identificador del nodo', () => {
    renderAt('nodo-01');
    expect(address()).toBe('/nodos/ficha');
    expect(container.querySelector('.node-kit')).not.toBeNull();
  });

  it('una dirección vieja con el identificador abre la ficha y lo quita de la dirección', () => {
    render('/finca/nodos/nodo-01');
    expect(address()).toBe('/nodos/ficha');
    expect(container.querySelector('.node-kit')).not.toBeNull();
  });

  it('sin nodo elegido pide elegir uno', () => {
    render(NODE_DETAIL_PATH);
    expect(container.textContent).toContain('Elija un nodo en Nodos');
  });

  it('elegir la válvula en la lista resalta esa pieza y dice si está regando', () => {
    renderAt('nodo-01');
    const valve = [...container.querySelectorAll('button')].find(
      (button) => button.textContent.trim() === 'Válvula',
    );
    act(() => valve.click());
    expect(container.querySelector('.node-kit').dataset.spot).toBe('valve');
    expect(container.querySelector('.node-part').textContent).toContain('Abierta: regando');
  });
});
