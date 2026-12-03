import { describe, expect, it } from 'vitest';

import { kitStateOf, kitStyleOf } from './nodeKit';

const device = (overrides = {}) => ({
  online: true,
  valve_open: false,
  latest_reading: { soil_moisture_pct: 38.5, stale: false },
  ...overrides,
});

describe('kitStateOf', () => {
  it('en línea, con lecturas viejas o sin conexión cambia el tono del LED', () => {
    expect(kitStateOf(device())).toMatchObject({ status: 'online', led: 'ok' });
    expect(
      kitStateOf(device({ latest_reading: { soil_moisture_pct: 40, stale: true } })),
    ).toMatchObject({ status: 'stale', led: 'warning' });
    expect(kitStateOf(device({ online: false }))).toMatchObject({
      status: 'offline',
      led: 'danger',
    });
  });

  it('la humedad va de 0 a 1 y se recorta fuera de rango', () => {
    expect(kitStateOf(device()).soil).toBeCloseTo(0.385);
    expect(kitStateOf(device({ latest_reading: { soil_moisture_pct: 104 } })).soil).toBe(1);
    expect(kitStateOf(device({ latest_reading: null })).soil).toBeNull();
  });

  it('la tierra se ve mojada solo con la válvula abierta', () => {
    expect(kitStateOf(device()).irrigating).toBe(false);
    expect(kitStateOf(device({ valve_open: true })).irrigating).toBe(true);
  });
});

describe('kitStyleOf', () => {
  it('sin lectura de suelo deja el vidrio sin agua', () => {
    const style = kitStyleOf(kitStateOf(device({ latest_reading: null, valve_open: true })));
    expect(style).toEqual({ '--kit-led': 'var(--ok)', '--kit-soil': 0, '--kit-irrigating': 1 });
  });
});
