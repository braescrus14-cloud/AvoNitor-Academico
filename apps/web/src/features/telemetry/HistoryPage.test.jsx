import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { apiDownload, apiFetch } from '@/lib/api/client';

import { ConsoleContext } from '@/hooks/useConsole';

import { HistoryPage } from './HistoryPage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
  apiDownload: vi.fn(),
}));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** Deja correr las promesas pendientes dentro de `act`. */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

describe('HistoryPage', () => {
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
    vi.mocked(apiFetch).mockReset();
  });

  it('sin nodos lo dice en vez de quedarse cargando la gráfica', async () => {
    vi.mocked(apiFetch).mockResolvedValue([]);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <ConsoleContext.Provider value={{ selectedNodeId: null, selectNode: () => {} }}>
            <HistoryPage />
          </ConsoleContext.Provider>
        </QueryClientProvider>,
      ),
    );
    // Espera a que lleguen los datos: mientras tanto se ve el esqueleto de carga.
    for (let round = 0; round < 20 && container.querySelector('[role="status"]'); round += 1) {
      await settle();
    }
    expect(container.textContent).toContain('No hay nodos registrados todavía');
  });

  it('abre con todas las variables, cada una en su propia fila', async () => {
    vi.mocked(apiFetch).mockImplementation((path) =>
      Promise.resolve(
        path.startsWith('/telemetry/recent')
          ? { node_id: 'nodo-a', interval_s: 5, readings: [] }
          : path.startsWith('/devices')
            ? [{ node_id: 'nodo-a', name: 'Nodo A', online: true }]
            : [],
      ),
    );
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <ConsoleContext.Provider value={{ selectedNodeId: 'nodo-a', selectNode: () => {} }}>
            <HistoryPage />
          </ConsoleContext.Provider>
        </QueryClientProvider>,
      ),
    );
    for (let round = 0; round < 20 && !container.querySelector('.history-panels'); round += 1) {
      await settle();
    }
    const chips = container.querySelectorAll('[aria-label="Qué ver"] [aria-pressed]');
    // Las cuatro del nodo; el pH tiene su pantalla y la API no lo grafica (daba 422).
    expect(chips.length).toBe(4);
    expect([...chips].every((chip) => chip.getAttribute('aria-pressed') === 'true')).toBe(true);
    const panels = container.querySelector('.history-panels');
    expect(panels.className).toBe('history-panels');
    expect(panels.children.length).toBe(4);
    const paths = vi.mocked(apiFetch).mock.calls.map(([path]) => path);
    expect(paths.some((path) => path.includes('soil_ph'))).toBe(false);
  });

  it('descarga el CSV del nodo en horas en punto; en vivo, las últimas 24 h', async () => {
    vi.mocked(apiFetch).mockImplementation((path) =>
      Promise.resolve(
        path.startsWith('/telemetry/recent')
          ? { node_id: 'nodo-a', interval_s: 5, readings: [] }
          : path.startsWith('/devices')
            ? [{ node_id: 'nodo-a', name: 'Nodo A', online: true }]
            : [],
      ),
    );
    vi.mocked(apiDownload).mockResolvedValue('avonitor.csv');
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <ConsoleContext.Provider value={{ selectedNodeId: 'nodo-a', selectNode: () => {} }}>
            <HistoryPage />
          </ConsoleContext.Provider>
        </QueryClientProvider>,
      ),
    );
    for (let round = 0; round < 20 && !container.querySelector('.history-panels'); round += 1) {
      await settle();
    }
    expect(container.querySelector('.dataset-download').textContent).toContain(
      'Nodo A, por hora, últimas 24 h',
    );
    const button = [...container.querySelectorAll('button')].find((item) =>
      item.textContent.includes('Descargar CSV'),
    );
    act(() => button.click());
    await settle();

    const [path, fallback] = vi.mocked(apiDownload).mock.calls[0];
    const query = new URL(path, 'http://api').searchParams;
    expect(query.get('node_id')).toBe('nodo-a');
    const span = Date.parse(query.get('to')) - Date.parse(query.get('from'));
    expect(span).toBe(24 * 3_600_000);
    expect(query.get('from')).toMatch(/T\d{2}:00:00Z$/);
    expect(fallback).toBe('avonitor-nodo-a.csv');
  });
});
