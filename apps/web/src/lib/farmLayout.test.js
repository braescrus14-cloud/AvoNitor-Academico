import { describe, expect, it } from 'vitest';

import {
  buildFarmLayout,
  convexHull,
  placeDevices,
  terrainHeight,
  toLocalMeters,
} from './farmLayout';

const farm = { latitude: 7.0811, longitude: -73.0498 };
const devices = [
  { node_id: 'nodo-01', name: 'Nodo 01', latitude: 7.0813, longitude: -73.0501 },
  { node_id: 'nodo-02', name: 'Nodo 02', latitude: 7.0806, longitude: -73.0494 },
];

describe('toLocalMeters', () => {
  it('ubica el norte con z negativa y el este con x positiva', () => {
    const north = toLocalMeters(farm, { latitude: 7.0821, longitude: -73.0498 });
    const east = toLocalMeters(farm, { latitude: 7.0811, longitude: -73.0488 });
    expect(north.z).toBeCloseTo(-110.5, 0);
    expect(east.x).toBeGreaterThan(100);
  });
});

describe('buildFarmLayout', () => {
  const layout = buildFarmLayout(farm, devices);

  it('respeta la distancia real entre los nodos', () => {
    const [a, b] = layout.nodes;
    const real = Math.hypot(
      toLocalMeters(farm, devices[0]).x - toLocalMeters(farm, devices[1]).x,
      toLocalMeters(farm, devices[0]).z - toLocalMeters(farm, devices[1]).z,
    );
    expect(Math.hypot(a.x - b.x, a.z - b.z)).toBeCloseTo(real, 5);
  });

  it('siembra árboles dentro de la finca y lejos de los nodos', () => {
    expect(layout.trees.length).toBeGreaterThan(100);
    for (const tree of layout.trees) {
      expect(Math.abs(tree.x)).toBeLessThanOrEqual(layout.bounds.halfX);
      for (const node of layout.nodes) {
        expect(Math.hypot(node.x - tree.x, node.z - tree.z)).toBeGreaterThanOrEqual(4);
      }
    }
  });

  it('da a cada nodo su tubería y mangueras de goteo', () => {
    expect(layout.pipes.map((pipe) => pipe.nodeId)).toEqual(['nodo-01', 'nodo-02']);
    expect(layout.pipes.every((pipe) => pipe.laterals.length > 0)).toBe(true);
  });

  it('es igual en cada carga', () => {
    expect(buildFarmLayout(farm, devices).trees[10]).toEqual(layout.trees[10]);
    expect(terrainHeight(12, 34)).toBe(terrainHeight(12, 34));
  });
});

describe('nodos sin coordenadas', () => {
  // Así llegan los nodos que se registraron solos con su primera telemetría.
  const unplaced = [
    { node_id: 'nodo-01', name: 'nodo-01', latitude: null, longitude: null },
    { node_id: 'nodo-02', name: 'nodo-02', latitude: null, longitude: null },
  ];

  it('se reparten cerca de la finca, cada uno en su punto', () => {
    const [a, b] = placeDevices(farm, unplaced);
    expect(a.estimated && b.estimated).toBe(true);
    for (const node of [a, b]) {
      const { x, z } = toLocalMeters(farm, node);
      expect(Math.hypot(x, z)).toBeCloseTo(30, 5);
    }
    expect([a.latitude, a.longitude]).not.toEqual([b.latitude, b.longitude]);
  });

  it('no mueve a los que sí tienen coordenadas', () => {
    const [placed] = placeDevices(farm, [devices[0], unplaced[1]]);
    expect(placed).toEqual({ ...devices[0], estimated: false });
  });

  it('arman el croquis con un lote por nodo', () => {
    const layout = buildFarmLayout(farm, unplaced);
    expect(layout.bounds.halfX).toBeLessThan(200);
    expect(layout.lots.map((lot) => lot.nodeId)).toEqual(['nodo-01', 'nodo-02']);
  });

  it('dos nodos en el mismo punto no rompen el croquis', () => {
    const twins = [devices[0], { ...devices[0], node_id: 'nodo-03', name: 'Nodo 03' }];
    const layout = buildFarmLayout(farm, twins);
    expect(layout.nodes).toHaveLength(2);
    expect(layout.lots.map((lot) => lot.nodeId)).toEqual(['nodo-01']);
  });
});

describe('convexHull', () => {
  it('deja fuera los puntos interiores', () => {
    const hull = convexHull([
      [0, 0],
      [4, 0],
      [4, 4],
      [0, 4],
      [2, 2],
    ]);
    expect(hull).toHaveLength(4);
    expect(hull).not.toContainEqual([2, 2]);
  });
});

describe('buildFarmLayout con la finca levantada', () => {
  const square = (lon, lat, size) => [
    [lon, lat],
    [lon + size, lat],
    [lon + size, lat + size],
    [lon, lat + size],
    [lon, lat],
  ];
  const features = [
    {
      kind: 'boundary',
      geometry: { type: 'Polygon', coordinates: [square(-73.051, 7.0798, 0.003)] },
    },
    {
      kind: 'plot',
      plot: 'Lote sur',
      geometry: { type: 'Polygon', coordinates: [square(-73.0505, 7.0801, 0.001)] },
    },
    { kind: 'water_source', geometry: { type: 'Point', coordinates: [-73.0508, 7.08] } },
    {
      kind: 'main_line',
      geometry: {
        type: 'LineString',
        coordinates: [
          [-73.0508, 7.08],
          [-73.0495, 7.0805],
        ],
      },
    },
    {
      kind: 'lateral_line',
      geometry: {
        type: 'LineString',
        coordinates: [
          [-73.0496, 7.0805],
          [-73.0493, 7.0807],
        ],
      },
    },
    {
      kind: 'tree_row',
      tree_count: 4,
      geometry: {
        type: 'LineString',
        coordinates: [
          [-73.0504, 7.0802],
          [-73.0498, 7.0802],
        ],
      },
    },
    { kind: 'valve', name: null, geometry: { type: 'Point', coordinates: [-73.0499, 7.0803] } },
  ];
  const layout = buildFarmLayout(farm, devices, features);

  it('dibuja lo levantado y no estima nada', () => {
    expect(layout.estimated).toEqual({ trees: false, lots: false, pipes: false, tank: false });
    expect(layout.trees).toHaveLength(4);
    expect(layout.lots.map((lot) => lot.name)).toEqual(['Lote sur']);
    expect(layout.boundary.at(-1)).toEqual(layout.boundary[0]);
    expect(layout.points).toMatchObject([{ kind: 'valve' }]);
  });

  it('el lindero entra completo en la finca dibujada', () => {
    for (const [x, , z] of layout.boundary) {
      expect(Math.abs(x)).toBeLessThanOrEqual(layout.bounds.halfX);
      expect(Math.abs(z)).toBeLessThanOrEqual(layout.bounds.halfZ);
    }
  });

  it('el tanque va en la fuente de agua y la tubería principal es de toda la finca', () => {
    const [shared, ...own] = layout.pipes;
    expect(shared).toMatchObject({ nodeId: null, laterals: [] });
    expect([shared.mains[0][0][0], shared.mains[0][0][2]]).toEqual([layout.tank.x, layout.tank.z]);
    // El lateral queda junto a nodo-02 (al sureste), no junto a nodo-01.
    expect(own.map((pipe) => pipe.laterals.length)).toEqual([0, 1]);
  });

  it('sin levantamiento lo estima todo, como antes', () => {
    expect(buildFarmLayout(farm, devices).estimated).toEqual({
      trees: true,
      lots: true,
      pipes: true,
      tank: true,
    });
  });
});

describe('nodo sin coordenadas con su sitio levantado', () => {
  const site = [-73.0503, 7.0809];
  const features = [
    { kind: 'node_site', node: 'nodo-03', geometry: { type: 'Point', coordinates: site } },
    { kind: 'node_site', node: null, geometry: { type: 'Point', coordinates: [-73.05, 7.081] } },
  ];
  const lost = { node_id: 'nodo-03', name: 'Nodo 03', latitude: null, longitude: null };

  it('va en su sitio, no en el anillo de los estimados', () => {
    const [placed] = placeDevices(farm, [lost], {
      'nodo-03': { latitude: 7.0809, longitude: -73.0503 },
    });
    expect(placed).toMatchObject({ latitude: 7.0809, longitude: -73.0503, estimated: false });
  });

  it('el croquis lo pone en su sitio y no dibuja la estaca encima', () => {
    const layout = buildFarmLayout(farm, [...devices, lost], features);
    const node = layout.nodes.find((item) => item.node_id === 'nodo-03');
    const [stake] = layout.points;
    const local = (point) => toLocalMeters(farm, { latitude: point[1], longitude: point[0] });
    // Misma distancia entre el nodo y la estaca que queda que entre sus sitios reales.
    const real = Math.hypot(
      local(site).x - local([-73.05, 7.081]).x,
      local(site).z - local([-73.05, 7.081]).z,
    );
    expect(layout.points).toHaveLength(1);
    expect(Math.hypot(node.x - stake.x, node.z - stake.z)).toBeCloseTo(real, 5);
  });
});
