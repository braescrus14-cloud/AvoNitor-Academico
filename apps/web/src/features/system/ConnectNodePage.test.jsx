import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { connectNodeLink } from '@/app/routes';
import { apiFetch } from '@/lib/api/client';

import { ConnectNodePage } from './ConnectNodePage';

vi.mock('@/lib/api/client', async (importOriginal) => ({
  ...(await importOriginal()),
  apiFetch: vi.fn(),
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 0)));

const NODES = [
  { node_id: 'nodo-01', farm_id: 'finca-uts', name: 'Nodo 01', lot: 'Lote 1' },
  { node_id: 'nodo-01', farm_id: 'finca-dos', name: 'Nodo del pozo', lot: 'Lote A' },
];
const PREPARED = {
  node_id: 'nodo-01',
  farm_id: 'finca-dos',
  username: 'nodo-01',
  password: 'clave-falsa-de-prueba',
  broker_host: 'broker.invalid',
  broker_port: 8883,
  tls: true,
  code: 'AVN1.YnJva2VyLmludmFsaWQ',
  prepared_at: '2026-11-24T15:00:00Z',
};
const step = (key, status, detail = '') => ({ key, label: key, status, detail });
const WAITING = {
  node_id: 'nodo-01',
  status: 'waiting',
  steps: ['server', 'reading', 'sensors', 'signal'].map((key) => step(key, 'waiting')),
};

describe('ConnectNodePage', () => {
  let container;
  let root;
  let check;

  beforeEach(() => {
    check = WAITING;
    vi.mocked(apiFetch).mockImplementation(async (path, options) => {
      if (path === '/farms') return [];
      if (path.startsWith('/devices?') || path === '/devices') return NODES;
      if (options?.method === 'POST') return PREPARED;
      return check;
    });
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    vi.mocked(apiFetch).mockReset();
  });

  async function render(entry = '/sistema/conectar-nodo') {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    act(() =>
      root.render(
        <QueryClientProvider client={client}>
          <MemoryRouter initialEntries={[entry]}>
            <ConnectNodePage />
          </MemoryRouter>
        </QueryClientProvider>,
      ),
    );
    for (let round = 0; round < 20 && container.querySelector('[role="status"]'); round += 1) {
      await settle();
    }
    await settle();
  }

  const button = (text) =>
    [...container.querySelectorAll('button')].find((item) => item.textContent.includes(text));

  it('llega con el nodo de la finca que se eligió y prepara su código', async () => {
    const { to, state } = connectNodeLink('finca-dos', 'nodo-01');
    await render({ pathname: to, state });
    expect(container.querySelector('select').value).toBe('finca-dos/nodo-01');

    act(() => button('Preparar código').click());
    await settle();
    expect(apiFetch).toHaveBeenCalledWith('/devices/nodo-01/connection-code?farm_id=finca-dos', {
      method: 'POST',
    });
    // La contraseña no se ve hasta pedirla.
    expect(container.textContent).not.toContain(PREPARED.password);
    act(() => button('Ver').click());
    expect(container.textContent).toContain(PREPARED.password);
    expect(container.querySelector('textarea').value).toBe(PREPARED.code);
    // Desde ahí la prueba en vivo solo cuenta lo que llegó después del código.
    await settle();
    expect(apiFetch).toHaveBeenCalledWith(
      '/devices/nodo-01/connection-check?farm_id=finca-dos&since=2026-11-24T15%3A00%3A00Z',
    );
  });

  it('copia el código al portapapeles y lo confirma en el botón', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    await render();
    act(() => button('Preparar código').click());
    await settle();
    await act(async () => button('Copiar código').click());
    expect(writeText).toHaveBeenCalledWith(PREPARED.code);
    expect(button('Copiado')).toBeTruthy();
  });

  it('el paso que falló dice qué revisar', async () => {
    check = {
      ...WAITING,
      status: 'problem',
      steps: [
        step('server', 'ok'),
        step('reading', 'problem', 'El servidor descartó un mensaje del nodo: x.'),
        step('sensors', 'waiting'),
        step('signal', 'waiting'),
      ],
    };
    await render();
    const failed = container.querySelector('.connect-check--problem');
    expect(failed.textContent).toContain('Revisar');
    expect(failed.textContent).toContain('descartó un mensaje');
    expect(container.textContent).toContain('Algo falló');
  });

  it('sin nodos manda a registrarlos primero', async () => {
    vi.mocked(apiFetch).mockResolvedValue([]);
    await render();
    expect(container.textContent).toContain('Registre el nodo en Fincas y nodos primero');
  });
});
