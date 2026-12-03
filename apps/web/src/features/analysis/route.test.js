import { describe, expect, it } from 'vitest';

import { routePath, routeStops } from './route';

describe('routeStops', () => {
  it('reparte las paradas a lo ancho y alterna arriba y abajo', () => {
    const stops = routeStops(4);
    expect(stops.map((stop) => stop.x)).toEqual([12.5, 37.5, 62.5, 87.5]);
    expect(stops[0].y).toBeGreaterThan(stops[1].y);
    expect(stops[2].y).toBe(stops[0].y);
  });
});

describe('routePath', () => {
  it('une las paradas pedidas con curvas que empiezan y terminan en ellas', () => {
    const stops = routeStops(4);
    const path = routePath(stops, 1, 3);
    expect(path.startsWith('M37.5 34')).toBe(true);
    expect(path.endsWith('87.5 34')).toBe(true);
    expect(path.match(/C/g)).toHaveLength(2);
  });

  it('un tramo de una sola parada no dibuja nada', () => {
    expect(routePath(routeStops(4), 2, 2)).toBe('');
  });
});
