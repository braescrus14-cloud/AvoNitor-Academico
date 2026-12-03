import { describe, expect, it } from 'vitest';

import {
  SAMPLE_WINDOW_MS,
  accuracyLevel,
  averagePosition,
  editablePoints,
  geometryOf,
  readyToSave,
  recentSamples,
  worstAccuracy,
} from './capture';

const A = { lon: -73.05, lat: 7.08, accuracy_m: 3 };
const B = { lon: -73.04, lat: 7.09, accuracy_m: 9 };

describe('averagePosition', () => {
  it('pesa más la lectura más precisa', () => {
    const mean = averagePosition([A, B]);
    // 1/3² = 9 veces el peso de 1/9²: el promedio queda a 1/10 del camino hacia B.
    expect(mean.lon).toBeCloseTo(-73.05 + 0.01 / 10, 9);
    expect(mean.lat).toBeCloseTo(7.08 + 0.01 / 10, 9);
    expect(mean.accuracy_m).toBeCloseTo((3 * 9 + 9) / 10, 9);
  });

  it('sin lecturas no hay posición', () => {
    expect(averagePosition([])).toBeNull();
  });
});

describe('recentSamples', () => {
  it('se queda con las lecturas de la ventana', () => {
    const now = 100_000;
    const old = { ...A, at: now - SAMPLE_WINDOW_MS - 1 };
    const fresh = { ...B, at: now - 1000 };
    expect(recentSamples([old, fresh], now)).toEqual([fresh]);
  });
});

describe('accuracyLevel', () => {
  it.each([
    [3, 'good'],
    [5, 'good'],
    [8, 'fair'],
    [10, 'fair'],
    [12, 'poor'],
    [null, 'none'],
  ])('%s m es %s', (accuracy, level) => {
    expect(accuracyLevel(accuracy)).toBe(level);
  });
});

describe('geometryOf', () => {
  it('arma el GeoJSON de cada figura en [longitud, latitud]', () => {
    expect(geometryOf('Point', [A])).toEqual({ type: 'Point', coordinates: [-73.05, 7.08] });
    expect(geometryOf('LineString', [A, B]).coordinates).toEqual([
      [-73.05, 7.08],
      [-73.04, 7.09],
    ]);
  });

  it('cierra el polígono repitiendo el primer punto', () => {
    const C = { lon: -73.04, lat: 7.08 };
    const ring = geometryOf('Polygon', [A, B, C]).coordinates[0];
    expect(ring).toHaveLength(4);
    expect(ring[3]).toEqual(ring[0]);
  });
});

describe('readyToSave', () => {
  it('pide un punto, dos o tres según la figura', () => {
    expect(readyToSave('Point', [A])).toBe(true);
    expect(readyToSave('LineString', [A])).toBe(false);
    expect(readyToSave('Polygon', [A, B])).toBe(false);
    expect(readyToSave('Polygon', [A, B, A])).toBe(true);
  });
});

describe('worstAccuracy', () => {
  it('guarda la peor precisión y no cuenta los puntos escritos a mano', () => {
    expect(worstAccuracy([A, B, { lon: 0, lat: 0, accuracy_m: null }])).toBe(9);
    expect(worstAccuracy([{ lon: 0, lat: 0, accuracy_m: null }])).toBeNull();
  });
});

describe('editablePoints', () => {
  it('quita el punto que cierra el polígono y deja las líneas y los puntos como están', () => {
    const ring = [
      [-73.05, 7.08],
      [-73.049, 7.08],
      [-73.049, 7.081],
      [-73.05, 7.08],
    ];
    expect(editablePoints({ type: 'Polygon', coordinates: [ring] })).toHaveLength(3);
    expect(editablePoints({ type: 'LineString', coordinates: ring.slice(0, 2) })).toEqual([
      { lon: -73.05, lat: 7.08, accuracy_m: null },
      { lon: -73.049, lat: 7.08, accuracy_m: null },
    ]);
    expect(editablePoints({ type: 'Point', coordinates: [-73.05, 7.08] })).toEqual([
      { lon: -73.05, lat: 7.08, accuracy_m: null },
    ]);
  });
});
