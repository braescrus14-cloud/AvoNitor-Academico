import { describe, expect, it } from 'vitest';

import { mergeRecentReadings, seriesOf, trendOf } from './live';

const reading = (second, soil, seq = second) => ({
  seq,
  ts: new Date(Date.UTC(2026, 9, 7, 14, 0, second)).toISOString(),
  soil_moisture_pct: soil,
});

describe('mergeRecentReadings', () => {
  it('agrega solo las lecturas nuevas y conserva las más recientes', () => {
    const previous = { node_id: 'nodo-01', readings: [reading(0, 40), reading(5, 40.1)] };
    const page = { node_id: 'nodo-01', readings: [reading(5, 40.1), reading(10, 40.2)] };
    const merged = mergeRecentReadings(previous, page, 2);
    expect(merged.readings.map((item) => item.seq)).toEqual([5, 10]);
  });

  it('acepta lecturas nuevas aunque el nodo se haya reiniciado y su seq vuelva a 0', () => {
    const previous = { node_id: 'nodo-01', readings: [reading(0, 40, 980)] };
    const page = { node_id: 'nodo-01', readings: [reading(5, 40.1, 0)] };
    expect(mergeRecentReadings(previous, page, 10).readings).toHaveLength(2);
  });

  it('descarta la caché de otro nodo', () => {
    const previous = { node_id: 'nodo-02', readings: [reading(0, 30)] };
    const page = { node_id: 'nodo-01', readings: [reading(5, 40)] };
    expect(mergeRecentReadings(previous, page, 10).readings).toEqual(page.readings);
  });
});

describe('trendOf', () => {
  it('compara la última lectura con la de hace un minuto', () => {
    const readings = [reading(0, 38), reading(30, 38.5), reading(65, 39), reading(70, 39.4)];
    const trend = trendOf(readings, 'soil_moisture_pct', 60_000);
    expect(trend.delta).toBeCloseTo(1.4);
    expect(trend.spanMs).toBe(70_000);
  });

  it('ignora las lecturas en que el sensor no dio valor', () => {
    const readings = [reading(0, 38), reading(5, null), reading(10, 37)];
    expect(trendOf(readings, 'soil_moisture_pct').delta).toBe(-1);
  });

  it('no inventa una tendencia con una sola lectura', () => {
    expect(trendOf([reading(0, 38)], 'soil_moisture_pct')).toBeNull();
  });
});

describe('seriesOf', () => {
  it('toma los últimos valores y conserva los huecos del sensor', () => {
    const readings = [reading(0, 1), reading(5, null), reading(10, 3)];
    expect(seriesOf(readings, 'soil_moisture_pct', 2)).toEqual([null, 3]);
  });

  it('dibuja la luz detectada (booleano de telemetry.v2) como 1 o 0', () => {
    const readings = [true, false, null].map((light, index) => ({
      ...reading(index * 5, 40),
      light_detected: light,
    }));
    expect(seriesOf(readings, 'light_detected')).toEqual([1, 0, null]);
  });
});
