import { describe, expect, it } from 'vitest';

import {
  bubbleAnchor,
  cumulativeWaterSeries,
  gapOf,
  getRange,
  irrigationAt,
  nodeSnapshots,
  positionOf,
  sampleSeries,
  timeTicks,
  trendTicks,
  waterAppliedBetween,
} from './timeline';

const at = (iso) => Date.parse(iso);
const points = [
  { ts: '2026-10-19T10:00:00Z', avg: 30 },
  { ts: '2026-10-19T11:00:00Z', avg: 40 },
  { ts: '2026-10-19T15:00:00Z', avg: 20 },
];

describe('sampleSeries', () => {
  it('interpola entre los puntos vecinos', () => {
    expect(sampleSeries(points, at('2026-10-19T10:30:00Z'))).toBe(35);
  });

  it('no inventa datos antes del primer punto ni en un hueco de conexión', () => {
    expect(sampleSeries(points, at('2026-10-19T09:00:00Z'))).toBeNull();
    expect(sampleSeries(points, at('2026-10-19T13:00:00Z'))).toBeNull();
    expect(sampleSeries(points, at('2026-10-19T18:00:00Z'))).toBeNull();
  });

  it('mantiene el último valor poco después del último punto', () => {
    expect(sampleSeries(points, at('2026-10-19T15:30:00Z'))).toBe(20);
  });
});

const commands = [
  {
    command_id: 'a',
    node_id: 'nodo-01',
    action: 'start',
    status: 'completed',
    issued_at: '2026-10-19T06:00:00Z',
    duration_s: 600,
    water_volume_l: 60,
  },
  {
    command_id: 'b',
    node_id: 'nodo-01',
    action: 'start',
    status: 'rejected',
    issued_at: '2026-10-19T08:00:00Z',
    duration_s: 600,
    water_volume_l: 0,
  },
  {
    command_id: 'c',
    node_id: 'nodo-02',
    action: 'start',
    status: 'accepted',
    issued_at: '2026-10-19T09:00:00Z',
    duration_s: 1200,
    water_volume_l: 120,
  },
  {
    command_id: 'd',
    node_id: 'nodo-02',
    action: 'stop',
    status: 'completed',
    issued_at: '2026-10-19T09:10:00Z',
    duration_s: 0,
    water_volume_l: null,
  },
];

describe('irrigationAt', () => {
  it('encuentra el riego que corría en ese instante', () => {
    expect(irrigationAt(commands, 'nodo-01', at('2026-10-19T06:05:00Z'))?.command.command_id).toBe(
      'a',
    );
    expect(irrigationAt(commands, 'nodo-01', at('2026-10-19T06:10:00Z'))).toBeNull();
  });

  it('ignora las órdenes rechazadas: la válvula nunca se abrió', () => {
    expect(irrigationAt(commands, 'nodo-01', at('2026-10-19T08:05:00Z'))).toBeNull();
  });

  it('corta el riego en la orden de apagado', () => {
    expect(irrigationAt(commands, 'nodo-02', at('2026-10-19T09:05:00Z'))).not.toBeNull();
    expect(irrigationAt(commands, 'nodo-02', at('2026-10-19T09:15:00Z'))).toBeNull();
  });
});

describe('agua aplicada', () => {
  it('suma la parte proporcional de un riego a medio camino', () => {
    const from = at('2026-10-19T00:00:00Z');
    expect(waterAppliedBetween(commands, from, at('2026-10-19T06:05:00Z'))).toBeCloseTo(30);
    expect(waterAppliedBetween(commands, from, at('2026-10-19T12:00:00Z'), 'nodo-01')).toBe(60);
  });

  it('arma una serie que nunca baja', () => {
    const series = cumulativeWaterSeries(
      commands,
      at('2026-10-19T00:00:00Z'),
      at('2026-10-19T12:00:00Z'),
      3_600_000,
    );
    const values = series.map((point) => point.avg);
    expect(values).toEqual([...values].sort((a, b) => a - b));
    expect(values.at(-1)).toBeGreaterThan(60);
  });
});

describe('eje', () => {
  it('pone marcas cada 3 h en 24 h', () => {
    const from = new Date(2026, 9, 18, 10).getTime();
    const ticks = timeTicks(from, from + 24 * 3_600_000);
    expect(ticks.every((tick) => new Date(tick.at).getHours() % 3 === 0)).toBe(true);
    expect(ticks.some((tick) => tick.major)).toBe(true);
  });

  it('acota la posición a la ventana', () => {
    expect(positionOf(5, 0, 10)).toBe(0.5);
    expect(positionOf(20, 0, 10)).toBe(1);
  });

  it('ancla la burbuja hacia adentro junto a los bordes para que no se salga', () => {
    // En vivo el cabezal está en el 100 %: centrada, la burbuja se salía 8 px a 390 px.
    expect(bubbleAnchor(100)).toBe('end');
    expect(bubbleAnchor(0)).toBe('start');
    expect(bubbleAnchor(50)).toBe('center');
  });
});

describe('nodeSnapshots', () => {
  const devices = [
    {
      node_id: 'nodo-01',
      name: 'Nodo 01',
      online: true,
      valve_open: false,
      latest_reading: { soil_moisture_pct: 41, ts: '2026-10-19T16:00:00Z' },
    },
    { node_id: 'nodo-02', name: 'Nodo 02', online: false, valve_open: false, latest_reading: null },
  ];
  const series = { 'nodo-01': { soil_moisture_pct: points } };

  it('en vivo usa lo que dice /devices', () => {
    const [first, second] = nodeSnapshots({ devices, series, commands, at: 0, live: true });
    expect(first).toMatchObject({ soil: 41, online: true, irrigating: false });
    expect(second).toMatchObject({ soil: null, online: false });
  });

  it('en reproducción lee la serie y el registro de riegos', () => {
    const replay = (iso) => nodeSnapshots({ devices, series, commands, at: at(iso), live: false });
    expect(replay('2026-10-19T10:30:00Z')[0]).toMatchObject({ soil: 35, online: true });
    expect(replay('2026-10-19T09:05:00Z')[1]).toMatchObject({ online: false, irrigating: true });
    expect(replay('2026-10-19T10:30:00Z')[1]).toMatchObject({ irrigating: false });
  });
});

describe('ventanas de las gráficas de las páginas', () => {
  const at = (text) => new Date(text).getTime();

  it('en 1 h marca cada 10 min y en 6 h cada hora, en horas redondas', () => {
    const minutes = (ticks) =>
      ticks.map(({ at: time }) => new Date(time).getHours() * 60 + new Date(time).getMinutes());
    const hour = trendTicks(at('2026-11-22T14:03:00'), at('2026-11-22T15:03:00'));
    expect(minutes(hour)).toEqual([850, 860, 870, 880, 890, 900]);
    const six = trendTicks(at('2026-11-22T09:30:00'), at('2026-11-22T15:30:00'));
    expect(six.map(({ at: time }) => new Date(time).getHours())).toEqual([10, 11, 12, 13, 14, 15]);
  });

  it('en 7 días marca cada medianoche como fecha', () => {
    const week = trendTicks(at('2026-11-15T12:00:00'), at('2026-11-22T12:00:00'));
    expect(week).toHaveLength(7);
    expect(week.every((tick) => tick.major)).toBe(true);
  });

  it('corta una línea de 5 min tras 15 min sin datos y una horaria tras 3 h', () => {
    expect(gapOf(getRange('1h'))).toBe(15 * 60_000);
    expect(gapOf(getRange('24h'))).toBe(3 * 3_600_000);
    const points = [
      { ts: '2026-11-22T14:00:00Z', avg: 10 },
      { ts: '2026-11-22T14:30:00Z', avg: 20 },
    ];
    const middle = Date.parse('2026-11-22T14:15:00Z');
    expect(sampleSeries(points, middle, 'avg', gapOf(getRange('1h')))).toBeNull();
    expect(sampleSeries(points, middle)).toBe(15);
  });
});
