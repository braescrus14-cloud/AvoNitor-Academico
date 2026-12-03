import { describe, expect, it } from 'vitest';

import { kindOf } from './kinds';
import { frameAround, pathOf, planProjection, positionsOf, scaleBar } from './plan';

// Un cuadrado de unos 100 m en Piedecuesta.
const LON = -73.0498;
const LAT = 7.0811;
const SIDE = 0.0009;
const SQUARE = {
  type: 'Polygon',
  coordinates: [
    [
      [LON, LAT],
      [LON + SIDE, LAT],
      [LON + SIDE, LAT + SIDE],
      [LON, LAT + SIDE],
      [LON, LAT],
    ],
  ],
};

describe('frameAround', () => {
  it('pone dos esquinas a la misma distancia en metros hacia cada lado', () => {
    const [[west, south], [east, north]] = frameAround([LON, LAT], 100);
    const { metersPerPx, project } = planProjection(
      [
        [west, south],
        [east, north],
      ],
      400,
      400,
      0,
    );
    const [x0, y0] = project([west, south]);
    const [x1, y1] = project([east, north]);
    expect((x1 - x0) * metersPerPx).toBeCloseTo(200, 3);
    expect((y0 - y1) * metersPerPx).toBeCloseTo(200, 3);
  });
});

describe('planProjection', () => {
  it('un punto tocado en el plano vuelve a la misma coordenada', () => {
    const { project, unproject } = planProjection(positionsOf(SQUARE), 400, 300, 20);
    const corner = [LON + SIDE, LAT + SIDE];
    const [lon, lat] = unproject(project(corner));
    expect(lon).toBeCloseTo(corner[0], 9);
    expect(lat).toBeCloseTo(corner[1], 9);
  });

  it('encuadra la figura sin deformarla y con el norte arriba', () => {
    const { project, metersPerPx } = planProjection(positionsOf(SQUARE), 400, 300, 20);
    const [x0, y0] = project([LON, LAT]);
    const [x1] = project([LON + SIDE, LAT]);
    const [, y1] = project([LON, LAT + SIDE]);
    // El lado más largo del encuadre (el alto, 260 px) es el que manda.
    expect(y0 - y1).toBeCloseTo(260, 0);
    // Un grado de longitud mide menos que uno de latitud (cos 7°): el ancho es un poco menor.
    expect((x1 - x0) / (y0 - y1)).toBeCloseTo(Math.cos((LAT * Math.PI) / 180), 3);
    expect(metersPerPx).toBeCloseTo((SIDE * 111_195) / 260, 1);
  });

  it('un solo punto se ve con un encuadre mínimo y no con un zoom infinito', () => {
    const { metersPerPx } = planProjection([[LON, LAT]], 400, 400, 20);
    expect(metersPerPx).toBeCloseTo(40 / 360, 3);
  });

  it('sin posiciones no hay plano', () => {
    expect(planProjection([], 400, 300, 20)).toBeNull();
  });
});

describe('pathOf', () => {
  it('cierra los polígonos y deja abiertas las líneas', () => {
    const project = ([lon, lat]) => [lon, lat];
    expect(pathOf(SQUARE, project).endsWith('Z')).toBe(true);
    const line = {
      type: 'LineString',
      coordinates: [
        [1, 2],
        [3, 4],
      ],
    };
    expect(pathOf(line, project)).toBe('M1.0 2.0 L3.0 4.0');
  });
});

describe('scaleBar', () => {
  it('elige un largo redondo cerca de un cuarto del ancho', () => {
    // 0,5 m por píxel en 400 px: un cuarto son 50 m.
    expect(scaleBar(0.5, 400)).toEqual({ meters: 50, px: 100 });
  });
});

describe('kindOf', () => {
  it('nombra los tipos conocidos y no rompe con uno nuevo', () => {
    expect(kindOf('valve').label).toBe('Válvula');
    expect(kindOf('pozo_profundo')).toMatchObject({ label: 'pozo_profundo', shape: 'Point' });
  });
});
