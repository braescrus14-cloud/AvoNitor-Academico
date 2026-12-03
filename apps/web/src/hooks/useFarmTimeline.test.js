import { describe, expect, it } from 'vitest';

import { keepSameSeries } from './useFarmTimeline';

const key = (farm, node, variable, from, to) => [
  'telemetry',
  'history',
  farm,
  node,
  variable,
  from,
  to,
];
const SIX_HOURS = key(
  'finca-uts',
  'nodo-01',
  'soil_moisture_pct',
  '2026-11-23T06:00:00.000Z',
  '2026-11-23T12:00:00.000Z',
);
const points = { points: [{ ts: '2026-11-23T11:55:00Z', value: 40 }] };

describe('keepSameSeries', () => {
  it('mientras avanza la ventana se sigue viendo la serie anterior', () => {
    const moved = key(
      'finca-uts',
      'nodo-01',
      'soil_moisture_pct',
      '2026-11-23T06:05:00.000Z',
      '2026-11-23T12:05:00.000Z',
    );
    expect(keepSameSeries(moved)(points, { queryKey: SIX_HOURS })).toBe(points);
  });

  it('no muestra la serie de otra finca, otro nodo, otra variable ni otro rango', () => {
    const others = [
      key('finca-dos', 'nodo-01', 'soil_moisture_pct', SIX_HOURS[5], SIX_HOURS[6]),
      key('finca-uts', 'nodo-02', 'soil_moisture_pct', SIX_HOURS[5], SIX_HOURS[6]),
      key('finca-uts', 'nodo-01', 'air_temperature_c', SIX_HOURS[5], SIX_HOURS[6]),
      key('finca-uts', 'nodo-01', 'soil_moisture_pct', '2026-11-22T12:00:00.000Z', SIX_HOURS[6]),
    ];
    for (const other of others) {
      expect(keepSameSeries(other)(points, { queryKey: SIX_HOURS })).toBeUndefined();
    }
    expect(keepSameSeries(SIX_HOURS)(undefined, undefined)).toBeUndefined();
  });
});
