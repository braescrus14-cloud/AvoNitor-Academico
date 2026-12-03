import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { SoilCalibrationCard } from './SoilCalibrationCard';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const calls = [];
vi.mock('@/hooks/useCurrentFarm', () => ({
  useCurrentFarm: () => ({ farm: { id: 'finca-uts' }, isReady: true }),
}));
vi.mock('@/lib/api/client', () => ({
  apiFetch: vi.fn(async (path, options) => {
    calls.push([options?.method ?? 'GET', path]);
    return { node_id: 'nodo-01', dry_adc: 4095, wet_adc: 1250, source: 'auto', updated_at: null };
  }),
}));

describe('SoilCalibrationCard', () => {
  let container;
  let root;

  beforeEach(() => {
    calls.length = 0;
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  async function render(isAdmin) {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    await act(async () => {
      root.render(
        <QueryClientProvider client={client}>
          <SoilCalibrationCard nodeId="nodo-01" isAdmin={isAdmin} />
        </QueryClientProvider>,
      );
    });
    // Deja que la consulta simulada se resuelva y la tarjeta se vuelva a pintar.
    await act(async () => new Promise((resolve) => setTimeout(resolve, 0)));
  }

  it('dice en palabras sencillas qué ajuste usa el nodo, sin dejar editarlo a un agricultor', async () => {
    await render(false);
    const text = container.textContent;
    expect(text).toContain('Ajustada por AvoNitor');
    expect(text).toContain('1250');
    expect(container.querySelector('form')).toBeNull();
    expect(calls).toEqual([
      ['GET', '/telemetry/soil-calibration?node_id=nodo-01&farm_id=finca-uts'],
    ]);
  });

  it('deja a un administrador guardar un ajuste a mano, después de confirmar', async () => {
    await render(true);
    const input = container.querySelectorAll('input')[1];
    const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    await act(async () => {
      setValue.call(input, '1100');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    const button = () =>
      [...container.querySelectorAll('button')].find((item) =>
        /guardar ajuste/i.test(item.textContent),
      );
    await act(async () => button().click());
    expect(calls.map(([method]) => method)).not.toContain('PUT');
    expect(container.textContent).toContain('¿Seguro?');
    await act(async () => button().click());
    await act(async () => new Promise((resolve) => setTimeout(resolve, 0)));
    expect(calls.map(([method]) => method)).toContain('PUT');
  });
});

describe('SoilCalibrationCard sin sentido', () => {
  it('no deja guardar si la seca no supera a la mojada en 500', async () => {
    const container = document.createElement('div');
    document.body.append(container);
    const root = createRoot(container);
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    await act(async () => {
      root.render(
        <QueryClientProvider client={client}>
          <SoilCalibrationCard nodeId="nodo-01" isAdmin />
        </QueryClientProvider>,
      );
    });
    await act(async () => new Promise((resolve) => setTimeout(resolve, 0)));
    const input = container.querySelectorAll('input')[1];
    const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    await act(async () => {
      setValue.call(input, '3900');
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    expect(container.textContent).toContain('por lo menos 500');
    act(() => root.unmount());
    container.remove();
  });
});
