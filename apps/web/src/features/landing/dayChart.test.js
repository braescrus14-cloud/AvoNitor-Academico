import { describe, expect, it } from 'vitest';

import { columnScale, HOUR_MS, nightBands, pointsInWindow, windowStats } from './dayChart';

const at = (hour, day = 20) => new Date(2026, 9, day, hour).getTime();

describe('pointsInWindow', () => {
  it('deja los puntos de la ventana, en orden y sin valores vacíos', () => {
    const points = [
      { ts: new Date(at(3)).toISOString(), avg: 30 },
      { ts: new Date(at(1)).toISOString(), avg: 20 },
      { ts: new Date(at(2)).toISOString(), avg: null },
      { ts: new Date(at(5)).toISOString(), avg: 50 },
    ];
    expect(pointsInWindow(points, at(1), at(5))).toEqual([
      { at: at(1), value: 20 },
      { at: at(3), value: 30 },
    ]);
  });
});

describe('windowStats', () => {
  it('da el mínimo, el máximo, cuándo ocurrieron y el promedio', () => {
    const stats = windowStats([
      { at: 1, value: 20 },
      { at: 2, value: 10 },
      { at: 3, value: 30 },
    ]);
    expect(stats).toEqual({ min: 10, minAt: 2, max: 30, maxAt: 3, avg: 20 });
  });

  it('sin puntos no inventa cifras', () => {
    expect(windowStats([])).toBeNull();
  });
});

describe('columnScale', () => {
  it('redondea el techo por encima del máximo y reparte las marcas desde la base', () => {
    expect(columnScale(53.9, 0)).toEqual({ ceiling: 60, ticks: [0, 20, 40, 60] });
    expect(columnScale(82_000, 0).ceiling).toBe(100_000);
  });

  it('una serie plana en la base sigue teniendo altura', () => {
    expect(columnScale(0, 0).ceiling).toBeGreaterThan(0);
  });
});

describe('nightBands', () => {
  it('marca de 18:00 a 6:00 y recorta los tramos a la ventana', () => {
    expect(nightBands(at(12), at(12, 21))).toEqual([{ start: at(18), end: at(6, 21) }]);
    expect(nightBands(at(2), at(4))).toEqual([{ start: at(2), end: at(4) }]);
  });

  it('un día completo tiene dos tramos si empieza de noche', () => {
    const from = at(3);
    const bands = nightBands(from, from + 24 * HOUR_MS);
    expect(bands).toEqual([
      { start: at(3), end: at(6) },
      { start: at(18), end: at(3, 21) },
    ]);
  });
});
