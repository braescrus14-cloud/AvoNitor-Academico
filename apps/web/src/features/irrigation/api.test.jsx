import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { apiFetch } from '@/lib/api/client';

import { useUpdateIrrigationSettings } from './api';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));
vi.mock('@/hooks/useCurrentFarm', () => ({
  useCurrentFarm: () => ({ farm: { id: 'finca-1' }, isReady: true }),
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const STATUS_KEY = ['irrigation', 'status', 'finca-1', 'nodo-01'];

/** Deja correr las promesas pendientes (consultas y mutaciones) dentro de `act`. */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

describe('useUpdateIrrigationSettings', () => {
  let container;
  let root;
  let client;
  let mutation;

  /** La página real también observa los nodos: su recarga no debe frenar el interruptor. */
  function Probe({ nodeId = 'nodo-01' }) {
    useQuery({ queryKey: ['devices'], queryFn: () => apiFetch('/devices') });
    mutation = useUpdateIrrigationSettings(nodeId);
    return null;
  }

  beforeEach(() => {
    // Por defecto la API no responde; cada prueba dice qué devuelve el PATCH.
    vi.mocked(apiFetch).mockReturnValue(new Promise(() => {}));
    client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    client.setQueryData(STATUS_KEY, { automatic_mode: false, online: true });
    container = document.createElement('div');
    root = createRoot(container);
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <Probe />
        </QueryClientProvider>,
      ),
    );
  });

  afterEach(() => {
    act(() => root.unmount());
    vi.mocked(apiFetch).mockReset();
  });

  it('el modo automático cambia antes de que responda la API', async () => {
    vi.mocked(apiFetch).mockReturnValue(new Promise(() => {}));
    act(() => mutation.mutate({ automatic_mode: true }));
    await settle();
    expect(client.getQueryData(STATUS_KEY)).toEqual({ automatic_mode: true, online: true });
  });

  it('vuelve al valor anterior si la API rechaza el cambio', async () => {
    vi.mocked(apiFetch).mockRejectedValue(new Error('Sin conexión'));
    act(() => mutation.mutate({ automatic_mode: true }));
    await settle();
    expect(client.getQueryData(STATUS_KEY)).toEqual({ automatic_mode: false, online: true });
  });

  it('termina con la respuesta, sin esperar a recargar nodos y alertas', async () => {
    let answer;
    vi.mocked(apiFetch).mockImplementation((path, options) =>
      options?.method === 'PATCH'
        ? new Promise((resolve) => {
            answer = resolve;
          })
        : new Promise(() => {}),
    );
    act(() => mutation.mutate({ automatic_mode: true }));
    await settle();
    await act(async () => answer({ automatic_mode: true }));
    await settle();
    expect(mutation.isPending).toBe(false);
  });

  it('si se elige otro nodo antes de que falle la API, no toca la caché del otro nodo', async () => {
    const otherKey = ['irrigation', 'status', 'finca-1', 'nodo-02'];
    client.setQueryData(otherKey, { automatic_mode: true, online: false });
    let fail;
    vi.mocked(apiFetch).mockImplementation((path, options) =>
      options?.method === 'PATCH'
        ? new Promise((_resolve, reject) => {
            fail = reject;
          })
        : new Promise(() => {}),
    );
    act(() => mutation.mutate({ automatic_mode: true }));
    await settle();
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <Probe nodeId="nodo-02" />
        </QueryClientProvider>,
      ),
    );
    await act(async () => fail(new Error('Sin conexión')));
    await settle();
    expect(client.getQueryData(STATUS_KEY)).toEqual({ automatic_mode: false, online: true });
    expect(client.getQueryData(otherKey)).toEqual({ automatic_mode: true, online: false });
  });
});
