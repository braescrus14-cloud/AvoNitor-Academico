import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ApiError, apiFetch } from '@/lib/api/client';

import { WeatherServicePage } from './WeatherServicePage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const NEVER_CHECKED = {
  provider: 'open-meteo',
  status: null,
  last_success_at: null,
  success_rate_24h_pct: null,
  checks: [],
};
const FAILED = {
  ...NEVER_CHECKED,
  status: 'error',
  success_rate_24h_pct: 0,
  checks: [
    { at: '2026-11-21T15:00:00Z', status: 'error', latency_ms: null, detail: 'Sin respuesta' },
  ],
};

const SERVICE = '/system/weather-service';
/** Consultas del estado del servicio; la página también pide las fincas (`/farms`). */
const serviceGets = () =>
  vi.mocked(apiFetch).mock.calls.filter(([path, options]) => path === SERVICE && !options?.method);

/** Deja correr las promesas pendientes (consultas y mutaciones) dentro de `act`. */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

describe('WeatherServicePage', () => {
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

  async function renderPage() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <WeatherServicePage />
        </QueryClientProvider>,
      ),
    );
    // Espera a que llegue el estado: mientras tanto se ve el esqueleto de carga.
    for (let round = 0; round < 20 && container.querySelector('[role="status"]'); round += 1) {
      await settle();
    }
  }

  it('sin consultas no dice «Con fallas»: dice que aún no hay ninguna', async () => {
    vi.mocked(apiFetch).mockImplementation(async (path) =>
      path === '/farms' ? [] : NEVER_CHECKED,
    );
    await renderPage();
    const text = container.textContent;
    expect(text).toContain('Sin consultas todavía');
    expect(text).toContain('Ninguno todavía');
    expect(text).toContain('Aún no hay consultas');
    expect(text).not.toContain('Con fallas');
    expect(text).not.toContain('null');
    // Sin fincas, la lluvia y el pronóstico no se quedan cargando: dicen qué falta.
    expect(container.querySelector('[role="status"]')).toBeNull();
    expect(text).toContain('Aún no hay fincas');
  });

  it('si la prueba falla vuelve a pedir el estado para mostrar la falla registrada', async () => {
    vi.mocked(apiFetch).mockImplementation((path, options) => {
      if (options?.method === 'POST') return Promise.reject(new ApiError(502, 'Sin respuesta'));
      if (path === '/farms') return Promise.resolve([]);
      return Promise.resolve(serviceGets().length > 1 ? FAILED : NEVER_CHECKED);
    });
    await renderPage();
    const probar = [...container.querySelectorAll('button')].find(
      (button) => button.textContent === 'Probar conexión',
    );
    act(() => probar.click());
    await settle();
    await settle();
    expect(serviceGets()).toHaveLength(2);
    expect(container.textContent).toContain('Con fallas');
    expect(container.textContent).toContain('Sin respuesta');
  });
});
