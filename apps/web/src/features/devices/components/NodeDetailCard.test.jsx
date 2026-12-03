import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import { NodeDetailCard } from './NodeDetailCard';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

const DEVICE = {
  node_id: 'nodo-01',
  name: 'nodo-01',
  lot: 'Lote 1',
  online: false,
  last_seen_at: '2026-11-21T21:01:00Z',
  rssi_dbm: null,
  firmware_version: '1.5.0',
  latitude: null,
  longitude: null,
};

describe('NodeDetailCard', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  const render = (device) =>
    act(() => root.render(<NodeDetailCard device={device} selected={false} onSelect={() => {}} />));
  const terms = () => [...container.querySelectorAll('dt')].map((term) => term.textContent);
  const valueOf = (term) =>
    [...container.querySelectorAll('dt')].find((item) => item.textContent === term)
      .nextElementSibling.textContent;

  it('con un solo sensor (nodo real, telemetry.v2) muestra la humedad del suelo', () => {
    render({ ...DEVICE, latest_reading: { soil_moisture_pct: 55, sensors: null } });
    expect(terms()).toContain('Humedad del suelo');
    expect(terms()).not.toContain('Suelo · Sensor 1');
  });

  it('con dos sensores agrega cada uno, y un dato faltante dice «Sin dato», no «— %»', () => {
    render({
      ...DEVICE,
      latest_reading: {
        soil_moisture_pct: null,
        sensors: { soil_moisture_1_pct: 38, soil_moisture_2_pct: 39.2 },
      },
    });
    expect(terms()).toEqual(expect.arrayContaining(['Suelo · Sensor 1', 'Suelo · Sensor 2']));
    expect(valueOf('Humedad del suelo')).toBe('Sin dato');
  });
});
