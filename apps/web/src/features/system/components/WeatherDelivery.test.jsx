import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { expect, it, vi } from 'vitest';

import { WeatherDelivery } from './WeatherDelivery';

vi.mock('@/hooks/useCurrentFarm', () => ({ useCurrentFarm: () => ({ farm: { name: 'Finca' } }) }));
vi.mock('@/hooks/useWeatherToday', () => ({
  useWeatherToday: () => ({
    isSuccess: true,
    data: {
      precipitation_mm: 3,
      precipitation_probability_pct: 81,
      fetched_at: '2026-11-22T15:00:00Z',
      source: 'open-meteo',
    },
  }),
}));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

it('no promete al modelo un clima que el core no le da', () => {
  const container = document.createElement('div');
  const root = createRoot(container);
  act(() => root.render(<WeatherDelivery />));
  // El core usa el pronóstico de 24 h y lo descarta a las 3 h (`FORECAST_MAX_AGE`).
  expect(container.textContent).not.toContain('Lo que recibe el modelo');
  expect(container.textContent).toContain('más de 3 h');
  act(() => root.unmount());
});
