/**
 * Lo levantado de la finca (ADR 0012) en el plano del croquis 3D: cada elemento como puntos
 * [x, z] en metros alrededor de la finca, y dónde van los árboles de cada hilera. No mide
 * nada: el área, el largo y los árboles que caben en una hilera los da la API.
 */

/** Distancia entre árboles si la hilera no la trae ni la API la contó. */
const FALLBACK_SPACING_M = 7;

/**
 * Puntos de la figura en el orden en que se marcaron. Un polígono pierde el punto que lo
 * cierra (es el mismo del inicio).
 *
 * @param {{ type: string, coordinates: any }} geometry GeoJSON en [longitud, latitud].
 * @returns {number[][]}
 */
function pointsOf(geometry) {
  if (geometry.type === 'Point') return [geometry.coordinates];
  if (geometry.type === 'LineString') return geometry.coordinates;
  return geometry.coordinates[0].slice(0, -1);
}

/**
 * Pasa lo levantado a metros del croquis.
 *
 * @param {{ kind: string, name?: string | null, plot?: string | null, tree_count?: number | null,
 *   geometry: object, properties?: object }[]} features Respuesta de `GET /farms/{id}/features`.
 * @param {(point: { latitude: number, longitude: number }) => { x: number, z: number }} project
 * @returns {{ kind: string, name: string | null, plot: string | null, node: string | null,
 *   treeCount: number | null,
 *   spacing: number | null, points: number[][] }[]}
 */
export function projectFeatures(features, project) {
  return features.map((feature) => ({
    kind: feature.kind,
    name: feature.name ?? null,
    plot: feature.plot ?? null,
    node: feature.node ?? null,
    treeCount: feature.tree_count ?? null,
    spacing: feature.properties?.spacing_m ?? null,
    points: pointsOf(feature.geometry).map(([longitude, latitude]) => {
      const { x, z } = project({ latitude, longitude });
      return [x, z];
    }),
  }));
}

/** Largo de una línea de puntos [x, z]. */
const lengthOf = (line) =>
  line.slice(1).reduce((sum, point, index) => sum + Math.hypot(...minus(point, line[index])), 0);

const minus = (a, b) => [a[0] - b[0], a[1] - b[1]];

/**
 * `count` puntos repartidos a la misma distancia sobre la línea, del primero al último.
 *
 * @param {number[][]} line
 * @param {number} count
 * @returns {number[][]}
 */
export function pointsAlong(line, count) {
  if (count <= 1 || line.length < 2) return line.slice(0, Math.max(0, count));
  const total = lengthOf(line);
  const spots = [];
  let segment = 0;
  let walked = 0;
  for (let index = 0; index < count; index += 1) {
    const target = (total * index) / (count - 1);
    while (segment < line.length - 2) {
      const step = Math.hypot(...minus(line[segment + 1], line[segment]));
      if (walked + step >= target) break;
      walked += step;
      segment += 1;
    }
    const [a, b] = [line[segment], line[segment + 1]];
    const step = Math.hypot(...minus(b, a)) || 1;
    const t = Math.min(1, (target - walked) / step);
    spots.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
  }
  return spots;
}

/**
 * Árboles levantados: los de cada hilera, tantos como contó la API, y los marcados uno a uno.
 * `row` es la hilera (los sueltos van cada uno en la suya).
 *
 * @param {ReturnType<typeof projectFeatures>} items
 * @returns {{ x: number, z: number, row: number }[]}
 */
export function surveyedTrees(items) {
  return items.flatMap((item, row) => {
    if (item.kind === 'tree') return [{ x: item.points[0][0], z: item.points[0][1], row }];
    if (item.kind !== 'tree_row') return [];
    const spacing = item.spacing ?? FALLBACK_SPACING_M;
    const count = item.treeCount ?? Math.floor(lengthOf(item.points) / spacing) + 1;
    return pointsAlong(item.points, count).map(([x, z]) => ({ x, z, row }));
  });
}

/** Punto medio de una línea, para saber a qué nodo queda más cerca. */
const middleOf = (line) => pointsAlong(line, 3)[1] ?? line[0];

/** Tipos de elemento que se dibujan como un punto con su marca. */
const POINT_KINDS = ['valve', 'node_site', 'landmark'];

/**
 * Lo levantado agrupado por tipo, para preguntar «¿hay tuberías?» sin recorrer todo. Trae una
 * lista (vacía si no hay) por cada tipo que dibuja el croquis.
 *
 * @param {ReturnType<typeof projectFeatures>} items
 * @returns {Record<string, ReturnType<typeof projectFeatures>>}
 */
export function groupByKind(items) {
  const plan = Object.fromEntries(
    ['boundary', 'plot', 'water_source', 'main_line', 'lateral_line', ...POINT_KINDS].map(
      (kind) => [kind, []],
    ),
  );
  items.forEach((item) => plan[item.kind]?.push(item));
  return plan;
}

/**
 * Tuberías levantadas, en [x, z]. Las principales llevan agua a toda la finca (`nodeId: null`:
 * corren si riega cualquier nodo); cada lateral va con el nodo más cercano a su punto medio.
 *
 * @param {ReturnType<typeof groupByKind>} plan
 * @param {{ node_id: string }[]} nodes
 * @param {(point: { x: number, z: number }) => number} nearest Índice del nodo más cercano.
 * @returns {{ nodeId: string | null, mains: number[][][], laterals: number[][][] }[]}
 */
function surveyedPipes(plan, nodes, nearest) {
  const shared = { nodeId: null, mains: plan.main_line.map((item) => item.points), laterals: [] };
  const own = nodes.map((node) => ({ nodeId: node.node_id, mains: [], laterals: [] }));
  plan.lateral_line.forEach((item) => {
    const [x, z] = middleOf(item.points);
    (nodes.length ? own[nearest({ x, z })] : shared).laterals.push(item.points);
  });
  return [shared, ...own];
}

/** Cierra un contorno repitiendo su primer punto. */
export const closeRing = (points) => [...points, points[0]];

/**
 * Lo levantado listo para dibujar sobre el relieve. `pipes` y `lots` quedan en `null` si no
 * se levantaron: el croquis los estima.
 *
 * @param {ReturnType<typeof groupByKind>} plan
 * @param {{
 *   drape: (points: number[][], lift?: number) => number[][],
 *   heightAt: (x: number, z: number) => number,
 *   nearest: (point: { x: number, z: number }) => number,
 *   nodes: { node_id: string }[],
 * }} ground `drape` apoya una línea [x, z] sobre el relieve; `nearest` da el nodo más cercano.
 */
export function drawSurvey(plan, { drape, heightAt, nearest, nodes }) {
  const hasPipes = plan.main_line.length + plan.lateral_line.length > 0;
  const boundary = plan.boundary[0];
  return {
    pipes: hasPipes
      ? surveyedPipes(plan, nodes, nearest).map((pipe) => ({
          ...pipe,
          mains: pipe.mains.map((line) => drape(line)),
          laterals: pipe.laterals.map((line) => drape(line, 0.15)),
        }))
      : null,
    lots: plan.plot.length
      ? plan.plot.map((item, index) => ({
          key: `plot-${index}`,
          name: item.plot,
          outline: drape(closeRing(item.points), 0.3),
        }))
      : null,
    boundary: boundary ? drape(closeRing(boundary.points), 0.35) : null,
    points: POINT_KINDS.flatMap((kind) =>
      plan[kind].map(({ name, node, points: [[x, z]] }) => ({
        kind,
        name,
        node,
        x,
        z,
        y: heightAt(x, z),
      })),
    ),
  };
}

/** Nombre de cada parte del croquis que puede ser estimada, en el orden en que se lista. */
const ESTIMATED_PARTS = { lots: 'lotes', trees: 'árboles', pipes: 'red de riego', tank: 'tanque' };
const listFormat = new Intl.ListFormat('es', { type: 'conjunction' });

/**
 * Aviso de lo que el croquis estima en vez de dibujar desde el levantamiento. «La finca aún no
 * está levantada» solo si no hay nada levantado: con el lindero o un sitio de nodo marcados,
 * eso ya sale del levantamiento y la leyenda dice qué partes siguen estimadas.
 *
 * @param {Record<keyof typeof ESTIMATED_PARTS, boolean>} estimated `layout.estimated`.
 * @param {boolean} [surveyed] Si la finca tiene algún elemento levantado.
 * @returns {string | null} `null` si todo sale del levantamiento.
 */
export function estimatedNote(estimated, surveyed = false) {
  const parts = Object.keys(ESTIMATED_PARTS).filter((part) => estimated[part]);
  if (!parts.length) return null;
  if (!surveyed && parts.length === Object.keys(ESTIMATED_PARTS).length) {
    return 'Croquis aproximado: la finca aún no está levantada';
  }
  return `Aproximado: ${listFormat.format(parts.map((part) => ESTIMATED_PARTS[part]))}`;
}
