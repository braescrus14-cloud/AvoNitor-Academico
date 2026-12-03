import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import {
  useIrrigationStatus,
  useSendIrrigationCommand,
  useUpdateIrrigationSettings,
} from '@/features/irrigation/api';
import { useConsole } from '@/hooks/useConsole';
import { apiFetch } from '@/lib/api/client';
import { clearSession, saveSession } from '@/lib/auth/session';
import { selectFarm } from '@/lib/currentFarm';

import { AppLayout } from './AppLayout';

vi.mock('@/lib/api/client', async (original) => ({ ...(await original()), apiFetch: vi.fn() }));
vi.mock('./ConsoleTopBar', () => ({ ConsoleTopBar: () => null }));
vi.mock('./MainNav', () => ({ MainNav: () => null }));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

let screen;

/** Una pantalla que trabaja sobre el nodo elegido, como Riego. */
function NodeScreen() {
  const { selectedNodeId, selectNode } = useConsole();
  useIrrigationStatus(selectedNodeId ?? undefined);
  const command = useSendIrrigationCommand(selectedNodeId);
  const settings = useUpdateIrrigationSettings(selectedNodeId);
  useEffect(() => {
    screen = { selectedNodeId, selectNode, command, settings };
  });
  return null;
}

describe('AppLayout con dos fincas', () => {
  let root;
  let client;
  let farmsFail;
  const urls = () => apiFetch.mock.calls.map(([url]) => url);
  const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 20)));

  beforeEach(async () => {
    farmsFail = false;
    apiFetch.mockReset().mockImplementation(async (url) => {
      if (url !== '/farms') return url.startsWith('/irrigation/nodes') ? {} : [];
      if (farmsFail) throw new Error('sin red');
      return [
        { id: 'finca-uno', name: 'Finca uno', municipality: 'A' },
        { id: 'finca-dos', name: 'Finca dos', municipality: 'B' },
      ];
    });
    selectFarm('finca-uno');
    client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    root = createRoot(document.createElement('div'));
    await act(async () =>
      root.render(
        <QueryClientProvider client={client}>
          <MemoryRouter initialEntries={['/riego']}>
            <Routes>
              <Route element={<AppLayout />}>
                <Route path="/riego" element={<NodeScreen />} />
              </Route>
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      ),
    );
    await settle();
  });

  afterEach(() => {
    act(() => root.unmount());
    client.clear();
  });

  it('al cambiar de finca suelta el nodo de la anterior: una orden iría a otra válvula', async () => {
    await act(async () => screen.selectNode('nodo-01'));
    expect(screen.selectedNodeId).toBe('nodo-01');
    await act(async () => selectFarm('finca-dos'));
    await settle();
    expect(screen.selectedNodeId).toBeNull();
  });

  it('las rutas de la válvula dicen la finca: el id del nodo se repite entre fincas', async () => {
    await act(async () => screen.selectNode('nodo-01'));
    await settle();
    await act(async () => {
      await screen.command.mutateAsync({ action: 'stop' });
      await screen.settings.mutateAsync({ automatic_mode: false });
    });
    for (const path of ['', '/commands', '/settings']) {
      expect(urls()).toContain(`/irrigation/nodes/nodo-01${path}?farm_id=finca-uno`);
    }
  });

  it('los avisos miran todas las fincas, no solo la que se ve', () => {
    expect(urls()).toContain('/alerts?status=new');
  });

  it('si falla un refresco de las fincas, lo demás sigue en vivo', async () => {
    farmsFail = true;
    await act(async () => client.refetchQueries({ queryKey: ['farms'] }));
    await settle();
    apiFetch.mockClear();
    await act(async () => client.refetchQueries({ queryKey: ['devices'], type: 'active' }));
    expect(urls()).toContain('/devices?farm_id=finca-uno');
  });
});

describe('AppLayout y la guía de primer uso', () => {
  let container;
  let root;
  let client;

  async function renderLayout() {
    client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    root = createRoot(container);
    await act(async () =>
      root.render(
        <QueryClientProvider client={client}>
          <MemoryRouter initialEntries={['/riego']}>
            <Routes>
              <Route element={<AppLayout />}>
                <Route path="/riego" element={null} />
              </Route>
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>,
      ),
    );
  }

  beforeEach(() => {
    apiFetch.mockReset().mockResolvedValue([]);
    saveSession({
      access_token: 'token-de-prueba',
      user: { id: 'u-guia', name: 'Ana', email: 'ana@avonitor.example', role: 'farmer' },
    });
    container = document.createElement('div');
    document.body.append(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    client.clear();
    container.remove();
    clearSession();
    localStorage.clear();
  });

  it('se muestra la primera vez y, una vez saltada, no vuelve a salir sola', async () => {
    await renderLayout();
    const dialog = container.querySelector('[role="dialog"]');
    expect(dialog.textContent).toContain('Le damos la bienvenida');

    const skip = [...dialog.querySelectorAll('button')].find(
      (button) => button.textContent === 'Saltar la guía',
    );
    act(() => skip.click());
    expect(container.querySelector('[role="dialog"]')).toBeNull();

    act(() => root.unmount());
    await renderLayout();
    expect(container.querySelector('[role="dialog"]')).toBeNull();
  });
});
