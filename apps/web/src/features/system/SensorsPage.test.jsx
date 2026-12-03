import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { apiFetch } from '@/lib/api/client';

import { SensorsPage } from './SensorsPage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** Deja correr las promesas pendientes dentro de `act`. */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

describe('SensorsPage', () => {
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

  it('sin nodos dice que no hay ninguno en vez de quedar en blanco', async () => {
    vi.mocked(apiFetch).mockResolvedValue([]);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <SensorsPage />
        </QueryClientProvider>,
      ),
    );
    // Espera a que lleguen los datos: mientras tanto se ve el esqueleto de carga.
    for (let round = 0; round < 20 && container.querySelector('[role="status"]'); round += 1) {
      await settle();
    }
    expect(container.textContent).toContain('No hay nodos registrados todavía');
  });
  it('un nodo sin lecturas en la hora lo dice y no repite su identificador', async () => {
    vi.mocked(apiFetch).mockResolvedValue([
      {
        node_id: 'nodo-01',
        name: 'nodo-01',
        online: false,
        last_seen_at: '2026-11-21T18:46:00Z',
        readings_last_hour: 0,
        expected_readings_per_hour: 60,
        packet_loss_pct: null,
        rssi_dbm: null,
        sensors: [],
        actuators: [],
      },
    ]);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <SensorsPage />
        </QueryClientProvider>,
      ),
    );
    for (let round = 0; round < 20 && container.querySelector('[role="status"]'); round += 1) {
      await settle();
    }
    const quality = container.querySelector('.link-quality').textContent;
    expect(quality).toContain('Sin lecturas');
    expect(quality).not.toContain('—');
    expect(quality).toContain('SeñalSin dato');
    expect(container.textContent.match(/nodo-01/g)).toHaveLength(1);
  });

  it('define el kit de un nodo y envía solo los modelos elegidos', async () => {
    const catalog = [
      { model: 'YL-100', label: 'Humedad del suelo', unit: '%', max_per_node: 2, specs: [] },
      { model: 'LDR', label: 'Luz', unit: 'sí/no', max_per_node: 1, specs: [] },
    ];
    const kit = {
      node_id: 'nodo-01',
      farm_id: 'finca-uts',
      name: 'Nodo 01',
      defined: false,
      items: [
        { model: 'YL-100', count: 1 },
        { model: 'LDR', count: 1 },
      ],
      sensors: [],
    };
    const responses = { '/system/kit-catalog': catalog, '/system/kits': [kit], '/farms': [] };
    vi.mocked(apiFetch).mockImplementation(async (path) => responses[path] ?? kit);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <SensorsPage />
        </QueryClientProvider>,
      ),
    );
    const click = (selector, text) =>
      act(() =>
        [...container.querySelectorAll(selector)]
          .find((element) => element.textContent.includes(text) || element.ariaLabel === text)
          .click(),
      );
    click('[role="radio"]', 'Kit por nodo');
    for (let round = 0; round < 20 && !container.textContent.includes('Definir kit'); round += 1) {
      await settle();
    }
    click('button', 'Definir kit');
    click('button', 'Agregar un YL-100');
    click('button', 'Quitar un LDR');
    click('button', 'Guardar kit');
    await settle();

    expect(apiFetch).toHaveBeenCalledWith('/system/kits/nodo-01?farm_id=finca-uts', {
      method: 'PUT',
      body: JSON.stringify({ items: [{ model: 'YL-100', count: 2 }] }),
    });
  });
});
