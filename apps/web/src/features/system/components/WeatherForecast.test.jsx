import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

import { useWeatherForecast } from '../api';
import { WeatherForecast } from './WeatherForecast';

vi.mock('@/hooks/useCurrentFarm', () => ({ useCurrentFarm: () => ({ farm: { name: 'Finca' } }) }));
vi.mock('../api', () => ({ useWeatherForecast: vi.fn() }));

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const HOUR_MS = 3_600_000;
const FIRST = Date.parse('2026-11-22T15:00:00Z');
const hours = Array.from({ length: 24 }, (_, step) => ({
  hour: new Date(FIRST + step * HOUR_MS).toISOString(),
  precipitation_mm: step === 3 ? 2.5 : 0,
  precipitation_probability_pct: step === 3 ? 80 : 10,
  et0_mm: 0.2,
}));
const answer = (forecast) => ({ isSuccess: true, data: { farm_id: 'finca-uts', forecast } });

let container;
let root;

beforeEach(() => {
  container = document.createElement('div');
  root = createRoot(container);
});

afterEach(() => act(() => root.unmount()));

it('muestra las sumas del core y una barra por hora del pronóstico', () => {
  vi.mocked(useWeatherForecast).mockReturnValue(
    answer({
      window: {
        issued_at: '2026-11-22T14:02:00Z',
        precipitation_mm: 2.5,
        precipitation_probability_pct: 80,
        hours: 24,
      },
      current: true,
      hours,
    }),
  );
  act(() => root.render(<WeatherForecast />));
  expect(container.textContent).toContain('2,5');
  expect(container.textContent).toContain('80');
  expect(container.textContent).toContain('El modelo de riego lo está usando');
  expect(container.querySelectorAll('.balance-chart__slot')).toHaveLength(24);
  expect(container.textContent).toContain('probabilidad 80 %');
});

it('dice cuándo el pronóstico está vencido y cuándo todavía no hay', () => {
  vi.mocked(useWeatherForecast).mockReturnValue(
    answer({
      window: {
        issued_at: '2026-11-22T08:00:00Z',
        precipitation_mm: 0,
        precipitation_probability_pct: 10,
        hours: 24,
      },
      current: false,
      hours,
    }),
  );
  act(() => root.render(<WeatherForecast />));
  expect(container.textContent).toContain('el modelo decide sin clima');
  vi.mocked(useWeatherForecast).mockReturnValue(answer(null));
  act(() => root.render(<WeatherForecast />));
  expect(container.textContent).toContain('aún no tiene pronóstico');
});
