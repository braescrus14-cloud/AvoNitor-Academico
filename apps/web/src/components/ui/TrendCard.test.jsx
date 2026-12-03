import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { soilChart } from '@/lib/consoleCharts';

import { TrendCard } from './TrendCard';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const MINUTE_MS = 60_000;
const NOW = new Date('2026-11-22T15:00:00Z').getTime();
const nodes = [
  { node_id: 'nodo-a', name: 'Nodo A' },
  { node_id: 'nodo-b', name: 'Nodo B' },
];
// Nodo A sube de 40 a 46 % en la última media hora; Nodo B no envió nada en la ventana.
const soil = [0, 1, 2, 3, 4, 5, 6].map((index) => ({
  ts: new Date(NOW - (30 - index * 5) * MINUTE_MS).toISOString(),
  avg: 40 + index,
}));

const useFarmTimeline = vi.fn((range) => ({
  from: NOW - (range === '1h' ? 60 : 360) * MINUTE_MS,
  to: NOW,
  gapMs: 15 * MINUTE_MS,
  nodes,
  series: { 'nodo-a': { soil_moisture_pct: soil }, 'nodo-b': { soil_moisture_pct: [] } },
  isLoading: false,
}));
vi.mock('@/hooks/useFarmTimeline', () => ({ useFarmTimeline: (range) => useFarmTimeline(range) }));

describe('TrendCard', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    act(() =>
      root.render(
        <MemoryRouter>
          <TrendCard title="Comparación" charts={(timeline) => [soilChart(timeline)]} />
        </MemoryRouter>,
      ),
    );
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  it('abre en 6 h y cambia de ventana al elegir otra', () => {
    expect(container.textContent).toContain('Últimas 6 h · en vivo');
    expect(useFarmTimeline).toHaveBeenLastCalledWith('6h');
    const hour = [...container.querySelectorAll('[role="radio"]')].find(
      (button) => button.textContent === '1 h',
    );
    act(() => hour.click());
    expect(container.textContent).toContain('Últimas 1 h · en vivo');
    expect(useFarmTimeline).toHaveBeenLastCalledWith('1h');
  });

  it('da a cada nodo su valor, su cambio y su mínimo, promedio y máximo', () => {
    const [first, second] = container.querySelectorAll('.trend-panel__stats li');
    expect(first.textContent).toContain('Nodo A');
    expect(first.querySelector('.trend-panel__value').textContent).toBe('46,0 %');
    expect(first.querySelector('.trend').textContent).toContain('+6,0 %');
    expect(first.querySelector('.trend-panel__range').textContent).toBe('Mín40,0Prom43,0Máx46,0');
    expect(second.textContent).toContain('Sin lecturas en las últimas 6 h');
  });
});
