/**
 * Geometría del croquis 3D de la finca, en metros y alrededor del centro de la finca: dónde
 * va cada nodo (según sus coordenadas reales), los árboles de aguacate, las líneas de riego,
 * los lotes, el tanque y el camino. Lo que la finca ya tiene levantado (lindero, lotes,
 * tuberías, hileras, fuente de agua, válvulas) se dibuja donde se marcó; lo que falta se
 * estima y queda señalado en `estimated`. El relieve es estilizado (lib/noise.js).
 */
import { fbm, seededRandom } from './noise';
import { closeRing, drawSurvey, groupByKind, projectFeatures, surveyedTrees } from './surveyLayout';

/** Metros por grado de latitud (aproximación esférica, suficiente para una finca). */
const METERS_PER_DEG_LAT = 110_540;
const METERS_PER_DEG_LON_EQUATOR = 111_320;
/** Margen alrededor de los nodos para dibujar la finca. */
const FARM_PADDING_M = 45;
const FARM_MIN_HALF_M = 80;
/** Distancia entre árboles: el aguacate se siembra a 6–8 m. */
const TREE_SPACING_M = 7;
const ROW_ANGLE_RAD = 0.21;
/** Radio libre alrededor de cada nodo y del tanque, para que no los tape un árbol. */
const CLEARANCE_M = 4;
/** Tamaño del terreno completo, con las montañas del horizonte. */
export const TERRAIN_SIZE_M = 900;
const MOUNTAINS_FROM_M = 170;
const FOREST_TREES = 900;
const LAYOUT_SEED = 2026;
/** Radio del anillo donde se dibujan los nodos sin coordenadas registradas. */
const UNPLACED_RING_M = 30;

/**
 * Altura del terreno en un punto. Dentro de la finca es una ladera suave; desde
 * `MOUNTAINS_FROM_M` sube hacia las montañas que cierran el horizonte.
 *
 * @param {number} x Metros hacia el este desde el centro de la finca.
 * @param {number} z Metros hacia el sur desde el centro de la finca.
 * @returns {number} Metros.
 */
export function terrainHeight(x, z) {
  const hills = 9 * fbm(x / 140 + 3.1, z / 140 + 7.7);
  const slope = -z * 0.035 + x * 0.012;
  const distance = Math.hypot(x, z);
  const rise = Math.max(0, distance - MOUNTAINS_FROM_M);
  const mountains = rise ** 1.32 * 0.07 * (0.45 + fbm(x / 90, z / 90, 5));
  return hills + slope + mountains;
}

/**
 * Pasa coordenadas geográficas a metros locales alrededor de `origin`.
 *
 * @param {{ latitude: number, longitude: number }} origin
 * @param {{ latitude: number, longitude: number }} point
 * @returns {{ x: number, z: number }} `x` hacia el este y `z` hacia el sur.
 */
export function toLocalMeters(origin, point) {
  const lonScale = METERS_PER_DEG_LON_EQUATOR * Math.cos((origin.latitude * Math.PI) / 180);
  return {
    x: (point.longitude - origin.longitude) * lonScale,
    z: -(point.latitude - origin.latitude) * METERS_PER_DEG_LAT,
  };
}

/**
 * Si el nodo tiene coordenadas. Un nodo que se registró solo, al llegar su primera
 * telemetría, no las tiene: la API da `latitude` y `longitude` en `null`.
 *
 * @param {{ latitude?: number | null, longitude?: number | null }} device
 * @returns {boolean}
 */
export function hasCoordinates(device) {
  return Number.isFinite(device.latitude) && Number.isFinite(device.longitude);
}

/**
 * Coordenadas con las que se dibuja cada nodo. Uno sin coordenadas va en el sitio que se le
 * marcó en el levantamiento (`sites`); si tampoco tiene sitio, se reparte en un anillo de
 * `UNPLACED_RING_M` alrededor del centro de la finca y queda con `estimated: true`. Sin esto
 * caían todos en (0, 0), a cientos de kilómetros de la finca y en el mismo punto.
 *
 * @template {{ node_id?: string, latitude?: number | null, longitude?: number | null }} T
 * @param {{ latitude: number, longitude: number }} farm
 * @param {T[]} devices
 * @param {Record<string, { latitude: number, longitude: number }>} [sites] Sitio levantado de
 *   cada nodo, por su `node_id`.
 * @returns {(T & { latitude: number, longitude: number, estimated: boolean })[]}
 */
export function placeDevices(farm, devices, sites = {}) {
  const unplaced = devices.filter((device) => !hasCoordinates(device) && !sites[device.node_id]);
  const lonScale = METERS_PER_DEG_LON_EQUATOR * Math.cos((farm.latitude * Math.PI) / 180);
  return devices.map((device) => {
    if (hasCoordinates(device)) return { ...device, estimated: false };
    if (sites[device.node_id]) return { ...device, ...sites[device.node_id], estimated: false };
    const angle = (2 * Math.PI * unplaced.indexOf(device)) / unplaced.length;
    return {
      ...device,
      latitude: farm.latitude - (Math.sin(angle) * UNPLACED_RING_M) / METERS_PER_DEG_LAT,
      longitude: farm.longitude + (Math.cos(angle) * UNPLACED_RING_M) / lonScale,
      estimated: true,
    };
  });
}

/** Rectángulo de la finca: los nodos con margen, centrado en el origen de la escena. */
function farmBounds(points) {
  const xs = points.map((point) => point.x);
  const zs = points.map((point) => point.z);
  const centerX = (Math.min(...xs) + Math.max(...xs)) / 2;
  const centerZ = (Math.min(...zs) + Math.max(...zs)) / 2;
  const halfX = Math.max(FARM_MIN_HALF_M, (Math.max(...xs) - Math.min(...xs)) / 2 + FARM_PADDING_M);
  const halfZ = Math.max(FARM_MIN_HALF_M, (Math.max(...zs) - Math.min(...zs)) / 2 + FARM_PADDING_M);
  return { centerX, centerZ, halfX, halfZ };
}

const nearestIndex = (point, nodes) => {
  let best = 0;
  nodes.forEach((node, index) => {
    if (
      Math.hypot(node.x - point.x, node.z - point.z) <
      Math.hypot(nodes[best].x - point.x, nodes[best].z - point.z)
    ) {
      best = index;
    }
  });
  return best;
};

/** Datos de dibujo de un árbol en (x, z): altura del suelo, nodo más cercano, tamaño y tono. */
const treeAt = (x, z, row, nodes, random) => ({
  x,
  z,
  y: terrainHeight(x, z),
  row,
  nodeIndex: nearestIndex({ x, z }, nodes),
  scale: 0.8 + random() * 0.45,
  shade: random(),
});

/** Árboles en surcos inclinados dentro de la finca, cada uno asignado al nodo más cercano. */
function plantOrchard(bounds, nodes, tank, random) {
  const trees = [];
  const cos = Math.cos(ROW_ANGLE_RAD);
  const sin = Math.sin(ROW_ANGLE_RAD);
  const reach = Math.hypot(bounds.halfX, bounds.halfZ);
  for (let row = -reach; row <= reach; row += TREE_SPACING_M) {
    for (let col = -reach; col <= reach; col += TREE_SPACING_M) {
      const x = col * cos - row * sin + (random() - 0.5) * 1.2;
      const z = col * sin + row * cos + (random() - 0.5) * 1.2;
      if (Math.abs(x) > bounds.halfX - 6 || Math.abs(z) > bounds.halfZ - 6) continue;
      const blocked = [...nodes, tank].some(
        (item) => Math.hypot(item.x - x, item.z - z) < CLEARANCE_M,
      );
      if (blocked) continue;
      trees.push(treeAt(x, z, Math.round(row / TREE_SPACING_M), nodes, random));
    }
  }
  return trees;
}

/** Línea elevada sobre el terreno entre puntos [x, z]. */
const drape = (points, lift = 0.25) => points.map(([x, z]) => [x, terrainHeight(x, z) + lift, z]);

/**
 * Tubería principal del tanque al nodo y una manguera de goteo por cada surco del lote
 * (estimadas). Cada red tiene `nodeId`: corre el agua cuando ese nodo riega.
 */
function layPipes(nodes, trees, tank) {
  return nodes.map((node, nodeIndex) => {
    const main = drape([
      [tank.x, tank.z],
      [tank.x, node.z],
      [node.x, node.z],
    ]);
    const rows = new Map();
    trees
      .filter((tree) => tree.nodeIndex === nodeIndex)
      .forEach((tree) => rows.set(tree.row, [...(rows.get(tree.row) ?? []), tree]));
    const laterals = [...rows.values()]
      .filter((row) => row.length > 1)
      .map((row) => {
        const sorted = [...row].sort((a, b) => a.x - b.x);
        return drape(
          sorted.map((tree) => [tree.x, tree.z]),
          0.15,
        );
      });
    return { nodeId: node.node_id, mains: [main], laterals };
  });
}

/** Contorno convexo de un conjunto de puntos (cadena monótona), en orden. */
export function convexHull(points) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (sorted.length < 3) return sorted;
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => {
    const hull = [];
    for (const point of list) {
      while (hull.length >= 2 && cross(hull.at(-2), hull.at(-1), point) <= 0) hull.pop();
      hull.push(point);
    }
    hull.pop();
    return hull;
  };
  return [...half(sorted), ...half([...sorted].reverse())];
}

/**
 * Límite de cada lote: el contorno de sus árboles, con 3 m de margen y cerrado. Un nodo sin
 * árboles propios (otro nodo está en el mismo punto) no tiene lote que dibujar.
 */
function outlineLots(nodes, trees) {
  return nodes.flatMap((node, nodeIndex) => {
    const own = trees.filter((tree) => tree.nodeIndex === nodeIndex);
    if (!own.length) return [];
    const center = own.reduce((sum, tree) => [sum[0] + tree.x, sum[1] + tree.z], [0, 0]);
    const cx = center[0] / Math.max(1, own.length);
    const cz = center[1] / Math.max(1, own.length);
    const hull = convexHull(own.map((tree) => [tree.x, tree.z])).map(([x, z]) => {
      const distance = Math.hypot(x - cx, z - cz) || 1;
      return [x + ((x - cx) / distance) * 3, z + ((z - cz) / distance) * 3];
    });
    const outline = drape(closeRing(hull), 0.3);
    return [{ key: node.node_id, nodeId: node.node_id, name: node.lot, outline }];
  });
}

/** Bosque alrededor de la finca, para que el croquis tenga paisaje y escala. */
function plantForest(bounds, random) {
  const forest = [];
  while (forest.length < FOREST_TREES) {
    const angle = random() * Math.PI * 2;
    const distance = 30 + random() * 330 + Math.max(bounds.halfX, bounds.halfZ);
    const x = Math.cos(angle) * distance;
    const z = Math.sin(angle) * distance;
    if (Math.abs(x) < bounds.halfX + 8 && Math.abs(z) < bounds.halfZ + 8) continue;
    forest.push({ x, z, y: terrainHeight(x, z), scale: 0.7 + random() * 0.9, shade: random() });
  }
  return forest;
}

/**
 * Arma el croquis 3D a partir de la finca, sus nodos y lo levantado.
 *
 * @param {{ latitude: number, longitude: number }} farm
 * @param {{ node_id: string, name: string, lot?: string, latitude: number | null, longitude: number | null }[]} devices
 * @param {Parameters<typeof projectFeatures>[0]} [features] Lo levantado de la finca.
 * @returns {{
 *   bounds: { halfX: number, halfZ: number },
 *   nodes: { node_id: string, name: string, lot?: string, x: number, y: number, z: number }[],
 *   trees: object[], forest: object[], pipes: object[],
 *   lots: { key: string, name: string, outline: number[][] }[],
 *   boundary: number[][] | null,
 *   points: { kind: string, name: string | null, node: string | null, x: number, y: number,
 *     z: number }[],
 *   tank: { x: number, y: number, z: number },
 *   road: number[][],
 *   estimated: { trees: boolean, lots: boolean, pipes: boolean, tank: boolean },
 * }} `estimated`: qué partes no salen del levantamiento sino de una estimación.
 */
export function buildFarmLayout(farm, devices, features = []) {
  const random = seededRandom(LAYOUT_SEED);
  const sites = Object.fromEntries(
    features
      .filter((feature) => feature.kind === 'node_site' && feature.node)
      .map(({ node, geometry: { coordinates } }) => [
        node,
        { latitude: coordinates[1], longitude: coordinates[0] },
      ]),
  );
  // Un nodo que se dibuja en su sitio ya marca ese punto: la estaca del sitio sobra.
  const atSite = devices
    .filter((device) => !hasCoordinates(device) && sites[device.node_id])
    .map((device) => device.node_id);
  const raw = placeDevices(farm, devices, sites).map((device) => ({
    ...device,
    ...toLocalMeters(farm, device),
  }));
  const survey = projectFeatures(features, (point) => toLocalMeters(farm, point));
  const marked = [...raw, ...survey.flatMap((item) => item.points.map(([x, z]) => ({ x, z })))];
  const { centerX, centerZ, halfX, halfZ } = farmBounds(marked.length ? marked : [{ x: 0, z: 0 }]);
  const nodes = raw.map((node) => {
    const x = node.x - centerX;
    const z = node.z - centerZ;
    return { node_id: node.node_id, name: node.name, lot: node.lot, x, z, y: terrainHeight(x, z) };
  });
  const centered = survey.map((item) => ({
    ...item,
    points: item.points.map(([x, z]) => [x - centerX, z - centerZ]),
  }));
  const plan = groupByKind(centered);
  const bounds = { halfX, halfZ };
  const [sourceX, sourceZ] = plan.water_source[0]?.points[0] ?? [-halfX + 10, 0];
  const tank = { x: sourceX, z: sourceZ, y: terrainHeight(sourceX, sourceZ) };
  const spots = surveyedTrees(centered);
  const trees = spots.length
    ? spots.map(({ x, z, row }) => treeAt(x, z, row, nodes, random))
    : plantOrchard(bounds, nodes, tank, random);
  const road = drape(
    [
      [-TERRAIN_SIZE_M / 2, 60],
      [-320, 20],
      [-230, 70],
      [-150, 10],
      [-halfX - 12, -12],
      [tank.x - 6, tank.z],
    ],
    0.1,
  );
  const drawn = drawSurvey(plan, {
    drape,
    heightAt: terrainHeight,
    nearest: (point) => nearestIndex(point, nodes),
    nodes,
  });
  return {
    bounds,
    nodes,
    trees,
    forest: plantForest(bounds, random),
    pipes: drawn.pipes ?? layPipes(nodes, trees, tank),
    lots: drawn.lots ?? outlineLots(nodes, trees),
    boundary: drawn.boundary,
    points: drawn.points.filter((point) => !atSite.includes(point.node)),
    tank,
    road,
    estimated: {
      trees: !spots.length,
      lots: !drawn.lots,
      pipes: !drawn.pipes,
      tank: !plan.water_source.length,
    },
  };
}
