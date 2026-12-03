import { describe, expect, it } from 'vitest';

import {
  chartValue,
  seriesPath,
  seriesRuns,
  seriesSummary,
  tickDecimals,
  valueDomain,
  valueTicks,
} from './timeChart';

const points = [
  { ts: '2026-10-19T00:00:00Z', avg: 30 },
  { ts: '2026-10-19T12:00:00Z', avg: 40 },
  { ts: '2026-10-20T00:00:00Z', avg: 20 },
];
const from = Date.parse('2026-10-19T00:00:00Z');
const to = Date.parse('2026-10-20T00:00:00Z');

describe('seriesRuns', () => {
  it('corta la serie donde faltan datos y deja los puntos aislados solos', () => {
    const hourly = (hour, avg) => ({
      ts: `2026-10-19T${String(hour).padStart(2, '0')}:00:00Z`,
      avg,
    });
    const runs = seriesRuns(
      [hourly(1, 10), hourly(2, 11), hourly(9, 30), hourly(15, 40), hourly(16, 41)],
      2 * 3_600_000,
    );
    expect(runs.map((run) => run.map((point) => point.avg))).toEqual([[10, 11], [30], [40, 41]]);
  });
});

describe('tickDecimals', () => {
  it('usa los decimales justos para que dos marcas no se lean igual', () => {
    expect(tickDecimals([20, 40, 60])).toBe(0);
    expect(tickDecimals([29.5, 30, 30.5])).toBe(1);
    expect(tickDecimals([29.75, 30, 30.25])).toBe(2);
  });
});

describe('chartValue', () => {
  it('nombra el estado de una serie de 0 y 1 y escribe los números con sus decimales', () => {
    expect(chartValue(1, 0, ['Cerrada', 'Abierta'])).toBe('Abierta');
    expect(chartValue(0.2, 0, ['Cerrada', 'Abierta'])).toBe('Cerrada');
    expect(chartValue(45.26, 1)).toBe('45,3');
    expect(chartValue(null, 1)).toBe('—');
  });
});

describe('seriesSummary', () => {
  it('resume solo los puntos de la ventana', () => {
    const outside = { ts: '2026-10-18T00:00:00Z', avg: 99 };
    expect(seriesSummary([outside, ...points], from, to)).toEqual({
      min: 20,
      max: 40,
      avg: 30,
      first: 30,
      last: 20,
      count: 3,
    });
  });

  it('sin puntos en la ventana no inventa un resumen', () => {
    expect(seriesSummary([], from, to)).toBeNull();
  });
});

describe('valueDomain', () => {
  it('cubre todas las series con margen', () => {
    const [min, max] = valueDomain([{ points }, { points: [{ avg: 50 }] }]);
    expect(min).toBeLessThan(20);
    expect(max).toBeGreaterThan(50);
  });

  it('incluye el piso pedido sin bajar de él', () => {
    expect(valueDomain([{ points: [{ avg: 10 }, { avg: 60 }] }], [0, 0])[0]).toBe(0);
  });
});

describe('valueTicks', () => {
  it('da marcas redondas dentro del rango', () => {
    const ticks = valueTicks([17, 53]);
    expect(ticks.length).toBeGreaterThanOrEqual(2);
    expect(ticks.every((tick) => tick >= 17 && tick <= 53 && tick % 5 === 0)).toBe(true);
  });
});

describe('seriesPath', () => {
  it('ubica el primer y el último punto en los bordes del lienzo', () => {
    const path = seriesPath(points, { from, to, domain: [20, 40], width: 100, height: 50 });
    expect(path.line.startsWith('M0.0 25.0')).toBe(true);
    expect(path.line.endsWith('L100.0 50.0')).toBe(true);
    expect(path.area.endsWith('Z')).toBe(true);
  });

  it('no dibuja con menos de dos puntos visibles', () => {
    expect(seriesPath(points.slice(0, 1), { from, to, domain: [0, 1], width: 1, height: 1 })).toBe(
      null,
    );
  });
});

describe('valueTicks con más marcas', () => {
  it('da cinco marcas redondas para las gráficas grandes', () => {
    expect(valueTicks([0, 100], 5)).toEqual([0, 25, 50, 75, 100]);
    // Litros sin decimales: con todo en 0 no salen marcas de 0,05 L.
    expect(valueTicks([0, 4], 5, 1)).toEqual([0, 1, 2, 3, 4]);
  });
});
