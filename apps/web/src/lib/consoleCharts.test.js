import { describe, expect, it } from 'vitest';

import { recommendationChart, soilChart, valveChart, waterChart } from './consoleCharts';

const HOUR_MS = 3_600_000;
const from = Date.parse('2026-05-10T00:00:00Z');
const to = from + 24 * HOUR_MS;
const nodes = [
  { node_id: 'nodo-01', name: 'Nodo 01' },
  { node_id: 'nodo-02', name: 'Nodo 02' },
];
const start = (id, nodeId, issuedAt, durationS, liters) => ({
  id,
  node_id: nodeId,
  action: 'start',
  status: 'completed',
  issued_at: issuedAt,
  duration_s: durationS,
  water_volume_l: liters,
});

describe('soilChart', () => {
  it('pone una serie por nodo con su nombre y un color distinto', () => {
    const series = { 'nodo-01': { soil_moisture_pct: [{ ts: 'x', avg: 30 }] } };
    const chart = soilChart({ nodes, series });
    expect(chart.series.map((item) => [item.label, item.tone])).toEqual([
      ['Nodo 01', 'node-1'],
      ['Nodo 02', 'node-2'],
    ]);
    expect(chart.series[1].points).toEqual([]);
  });

  it('con tres nodos no repite colores, y con uno usa el color de la variable', () => {
    const three = [...nodes, { node_id: 'nodo-03', name: 'Nodo 03' }];
    const tones = soilChart({ nodes: three, series: {} }).series.map((item) => item.tone);
    expect(new Set(tones).size).toBe(3);
    expect(soilChart({ nodes, series: {} }, [nodes[0]]).series[0].tone).toBe('soil');
  });

  it('resume la ventana con mínimo, promedio y máximo', () => {
    const chart = soilChart({ nodes, series: {} });
    expect(chart.describe({ min: 20, avg: 45.25, max: 87 })).toBe(
      'mín 20,0 · prom 45,3 · máx 87,0 %',
    );
  });
});

describe('resúmenes de los estados', () => {
  it('la válvula dice qué parte del tiempo estuvo abierta y el modelo cuántas veces pidió regar', () => {
    expect(valveChart({ nodes, commands: [], from, to }).describe({ avg: 0.125 })).toBe(
      'Abierta 13 % del tiempo',
    );
    expect(recommendationChart({ nodes }).describe({ avg: 0.25, count: 12 })).toBe(
      'Regar en 3 de 12 análisis',
    );
  });
});

describe('waterChart', () => {
  it('acumula los litros de los riegos dentro de la ventana', () => {
    const commands = [start('c1', 'nodo-01', '2026-05-10T06:00:00Z', 1200, 300)];
    const points = waterChart({ commands, from, to }).series[0].points;
    expect(points[0].avg).toBe(0);
    expect(points.at(-1).avg).toBeCloseTo(300);
  });
});

describe('valveChart', () => {
  it('marca 1 mientras la válvula del nodo estuvo abierta y 0 el resto del tiempo', () => {
    const commands = [start('c1', 'nodo-02', '2026-05-10T06:00:00Z', 3600, 200)];
    const chart = valveChart({ nodes, commands, from, to });
    const nodo2 = chart.series[1].points;
    const valueAt = (iso) => nodo2.find((point) => point.ts === iso)?.avg;
    expect(valueAt('2026-05-10T06:30:00.000Z')).toBe(1);
    expect(valueAt('2026-05-10T08:00:00.000Z')).toBe(0);
    expect(chart.series[0].points.every((point) => point.avg === 0)).toBe(true);
  });
});

describe('recommendationChart', () => {
  it('ordena las ejecuciones de cada nodo y marca 1 cuando se recomendó regar', () => {
    const runs = [
      { node_id: 'nodo-01', created_at: '2026-05-10T08:00:00Z', irrigation_recommended: false },
      { node_id: 'nodo-01', created_at: '2026-05-10T07:00:00Z', irrigation_recommended: true },
      { node_id: 'nodo-02', created_at: '2026-05-10T07:30:00Z', irrigation_recommended: true },
    ];
    const [nodo1] = recommendationChart({ nodes, runs }).series;
    expect(nodo1.points).toEqual([
      { ts: '2026-05-10T07:00:00Z', avg: 1 },
      { ts: '2026-05-10T08:00:00Z', avg: 0 },
    ]);
  });
});
