import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { toast } from 'sonner';

import { ApiError, apiFetch } from '@/lib/api/client';

import { SurveyPage } from './SurveyPage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));
vi.mock('@/hooks/useCurrentFarm', () => ({
  useCurrentFarm: () => ({ farm: { id: 'finca-uts', name: 'Finca UTS' } }),
}));
vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn(), warning: vi.fn(), info: vi.fn() },
}));

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const BOUNDARY = {
  id: 'f-1',
  kind: 'boundary',
  name: null,
  plot: null,
  geometry: {
    type: 'Polygon',
    coordinates: [
      [
        [-73.05, 7.08],
        [-73.049, 7.08],
        [-73.049, 7.081],
        [-73.05, 7.08],
      ],
    ],
  },
  properties: {},
  accuracy_m: 4,
  captured_at: null,
  updated_at: '2026-11-23T14:00:00Z',
  area_ha: 0.61,
  length_m: 365,
  tree_count: null,
  warnings: ['El lote Lote sur se sale del lindero'],
};

/** Deja correr las promesas pendientes (consultas y mutaciones) dentro de `act`. */
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

/** Escribe en el campo como lo haría el usuario (React escucha `input`). */
function type(input, value) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  act(() => {
    setter.call(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });
}

describe('SurveyPage', () => {
  let container;
  let root;

  const client = () => new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const render = () =>
    act(() =>
      root.render(
        <QueryClientProvider client={client()}>
          <SurveyPage />
        </QueryClientProvider>,
      ),
    );

  beforeEach(() => {
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (options?.method === 'POST')
        return { ...BOUNDARY, id: 'f-2', ...JSON.parse(options.body), warnings: [] };
      if (options?.method === 'PATCH') return { ...BOUNDARY, ...JSON.parse(options.body) };
      if (path.endsWith('/plots')) return [{ name: 'Lote sur', area_ha: null, variety: 'Hass' }];
      if (path.startsWith('/devices'))
        return [
          { node_id: 'nodo-01', name: 'Nodo 01', lot: 'Lote sur' },
          { node_id: 'nodo-02', name: 'Nodo 02', lot: 'Lote sur' },
        ];
      return [BOUNDARY];
    });
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    render();
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    vi.clearAllMocks();
    localStorage.clear();
  });

  /** Vuelve a montar la pantalla con la respuesta de la API que deja la prueba. */
  function remount() {
    act(() => root.unmount());
    root = createRoot(container);
    render();
  }

  /** Marca una válvula escribiendo sus coordenadas, sin guardarla. */
  function markValve() {
    act(() => button('Válvula').click());
    const [lat, lon] = container.querySelectorAll('.manual-point input');
    type(lat, '7,0805');
    type(lon, '-73,0495');
    act(() => button('Agregar punto').click());
  }

  const posts = () => vi.mocked(apiFetch).mock.calls.filter(([, o]) => o?.method === 'POST');

  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.includes(text));

  it('muestra lo levantado con sus medidas y advertencias, y lo dibuja en el plano', async () => {
    await settle();
    expect(container.textContent).toContain('Lindero');
    expect(container.textContent).toContain('0,61 ha · 365 m');
    expect(container.textContent).toContain('El lote Lote sur se sale del lindero');
    expect(container.querySelector('.survey-plan__feature--boundary')).not.toBeNull();
  });

  it('marca una válvula escribiendo sus coordenadas y la envía como punto', async () => {
    await settle();
    act(() => button('Válvula').click());
    const [lat, lon] = container.querySelectorAll('.manual-point input');
    type(lat, '7,0805');
    type(lon, '-73,0495');
    act(() => button('Agregar punto').click());
    expect(container.textContent).toContain('1 punto marcado');
    act(() => button('Guardar').click());
    await settle();
    const [path, options] = vi.mocked(apiFetch).mock.calls.find(([, o]) => o?.method === 'POST');
    expect(path).toBe('/farms/finca-uts/features');
    const body = JSON.parse(options.body);
    expect(body).toMatchObject({
      kind: 'valve',
      geometry: { type: 'Point', coordinates: [-73.0495, 7.0805] },
      properties: {},
      accuracy_m: null,
    });
    expect(body).not.toHaveProperty('plot');
    expect(container.textContent).toContain('Marque un punto');
  });

  it('el contorno de un lote no se guarda sin elegir el lote ni con menos de tres puntos', async () => {
    await settle();
    act(() => button('Lote').click());
    const [lat, lon] = container.querySelectorAll('.manual-point input');
    for (const [y, x] of [
      ['7,0801', '-73,0499'],
      ['7,0801', '-73,0492'],
      ['7,0807', '-73,0492'],
    ]) {
      expect(button('Guardar').disabled).toBe(true);
      type(lat, y);
      type(lon, x);
      act(() => button('Agregar punto').click());
    }
    expect(button('Guardar').disabled).toBe(true);
    const select = container.querySelector('select');
    act(() => {
      select.value = 'Lote sur';
      select.dispatchEvent(new Event('change', { bubbles: true }));
    });
    expect(button('Guardar').disabled).toBe(false);
  });

  it('sin red, lo marcado queda en el celular y se envía solo al volver la red', async () => {
    await settle();
    const answer = vi.mocked(apiFetch).getMockImplementation();
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (options?.method === 'POST') throw new TypeError('Failed to fetch');
      return answer(path, options);
    });
    markValve();
    act(() => button('Guardar').click());
    await settle();
    expect(container.textContent).toContain('1 elemento sin enviar');
    expect(container.textContent).toContain('Marque un punto');
    expect(JSON.parse(localStorage.getItem('avonitor.survey.pending.finca-uts'))).toHaveLength(1);

    vi.mocked(apiFetch).mockImplementation(answer);
    act(() => window.dispatchEvent(new Event('online')));
    await settle();
    await settle();
    expect(posts()).toHaveLength(2);
    expect(JSON.parse(posts()[1][1].body)).toMatchObject({ kind: 'valve' });
    expect(container.textContent).not.toContain('sin enviar');
    expect(localStorage.getItem('avonitor.survey.pending.finca-uts')).toBeNull();
  });

  it('un elemento pendiente que la API rechaza se descarta para no trabar a los demás', async () => {
    await settle();
    localStorage.setItem(
      'avonitor.survey.pending.finca-uts',
      JSON.stringify([{ localId: 'x', feature: { kind: 'valve', geometry: {} } }]),
    );
    const answer = vi.mocked(apiFetch).getMockImplementation();
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (options?.method === 'POST') throw new ApiError(422, 'La figura no es válida');
      return answer(path, options);
    });
    act(() => window.dispatchEvent(new Event('online')));
    await settle();
    expect(localStorage.getItem('avonitor.survey.pending.finca-uts')).toBeNull();
  });

  it.each([
    [401, 'Sesión vencida'],
    [503, 'Servicio no disponible'],
  ])('un pendiente que recibe %i se conserva para reintentar', async (status, detail) => {
    await settle();
    const pending = [{ localId: 'x', feature: { kind: 'valve', geometry: {} } }];
    localStorage.setItem('avonitor.survey.pending.finca-uts', JSON.stringify(pending));
    const answer = vi.mocked(apiFetch).getMockImplementation();
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (options?.method === 'POST') throw new ApiError(status, detail);
      return answer(path, options);
    });
    act(() => window.dispatchEvent(new Event('online')));
    await settle();
    expect(JSON.parse(localStorage.getItem('avonitor.survey.pending.finca-uts'))).toEqual(pending);
  });

  it('el borrador sigue ahí si se recarga la pantalla a mitad de la marcación', async () => {
    await settle();
    markValve();
    act(() => root.unmount());
    root = createRoot(container);
    render();
    await settle();
    expect(container.textContent).toContain('1 punto marcado');
  });

  it('corrige un elemento guardado desde su fila y envía solo lo que cambió', async () => {
    await settle();
    act(() => button('Corregir').click());
    const latitude = container.querySelector('[aria-label="Latitud del punto 3"]');
    type(latitude, '7,0812');
    act(() => button('Guardar cambios').click());
    await settle();
    const [path, options] = vi.mocked(apiFetch).mock.calls.find(([, o]) => o?.method === 'PATCH');
    expect(path).toBe('/farms/finca-uts/features/f-1');
    expect(Object.keys(JSON.parse(options.body))).toEqual(['geometry']);
    // El título no conjuga el género del tipo («Lindero corregido», «Válvula corregida»).
    expect(toast.success).toHaveBeenCalledWith('Corregido', {
      description: 'Lindero: 0,61 ha · 365 m',
    });
  });

  it('el sitio de un nodo se marca con el nodo, que pone el lote', async () => {
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (options?.method === 'POST') return { ...BOUNDARY, ...JSON.parse(options.body) };
      if (path.startsWith('/devices')) return [{ node_id: 'nodo-01', name: 'Nodo 01' }];
      if (path.endsWith('/plots')) return [{ name: 'Lote sur' }];
      return [{ ...BOUNDARY, id: 'f-9', kind: 'node_site', node: 'nodo-02' }];
    });
    remount();
    await settle();
    act(() => button('Sitio de nodo').click());
    const [nodeSelect] = container.querySelectorAll('select');
    expect([...nodeSelect.options].map((option) => option.textContent)).toEqual([
      'Todavía sin nodo',
      'Nodo 01',
    ]);
    act(() => {
      nodeSelect.value = 'nodo-01';
      nodeSelect.dispatchEvent(new Event('change', { bubbles: true }));
    });
    // Con el nodo elegido no se pide el lote: va en el del nodo.
    expect(container.querySelectorAll('select')).toHaveLength(1);
    const [lat, lon] = container.querySelectorAll('.manual-point input');
    type(lat, '7,0805');
    type(lon, '-73,0495');
    act(() => button('Agregar punto').click());
    act(() => button('Guardar').click());
    await settle();
    const body = JSON.parse(posts()[0][1].body);
    expect(body).toMatchObject({ kind: 'node_site', node: 'nodo-01' });
    expect(body).not.toHaveProperty('plot');
  });

  it('un nodo que ya tiene sitio no se puede elegir otra vez', async () => {
    vi.mocked(apiFetch).mockImplementation(async (path) => {
      if (path.startsWith('/devices')) return [{ node_id: 'nodo-01', name: 'Nodo 01' }];
      if (path.endsWith('/plots')) return [];
      return [{ ...BOUNDARY, kind: 'node_site', node: 'nodo-01' }];
    });
    remount();
    await settle();
    act(() => button('Sitio de nodo').click());
    const taken = container.querySelector('select option[value="nodo-01"]');
    expect(taken.disabled).toBe(true);
    expect(taken.textContent).toBe('Nodo 01 (ya tiene sitio)');
  });

  it('con el GPS encendido el plano no se toca: un roce al caminar no mueve lo marcado', async () => {
    await settle();
    expect(container.querySelector('.survey-plan--pickable')).not.toBeNull();
    act(() => button('Encender GPS').click());
    await settle();
    expect(container.querySelector('.survey-plan--pickable')).toBeNull();
    expect(container.textContent).toContain('Con el GPS encendido el plano no responde');
  });
});
