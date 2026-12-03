/**
 * Tipos de elemento que se marcan en el levantamiento de la finca (ADR 0012) y la figura que
 * lleva cada uno. Es el mismo catálogo de la API (`domains/farms/features.py`); la API
 * revisa la figura y responde 422 si no es la de su tipo.
 */

/** Puntos que necesita cada figura para poder guardarse. */
export const MIN_POINTS = Object.freeze({ Point: 1, LineString: 2, Polygon: 3 });

/**
 * @typedef {{
 *   kind: string,
 *   label: string,
 *   shape: 'Point' | 'LineString' | 'Polygon',
 *   icon: string,
 *   hint: string,
 *   needsPlot?: boolean,
 *   spacing?: boolean,
 *   node?: boolean,
 * }} FeatureKind `node`: se puede decir qué nodo va ahí (y entonces va en el lote del nodo).
 */

/** @type {FeatureKind[]} En el orden en que conviene levantar: de lo grande a lo pequeño. */
export const FEATURE_KINDS = [
  {
    kind: 'boundary',
    label: 'Lindero',
    shape: 'Polygon',
    icon: 'mountain',
    hint: 'Camine el borde de la finca y marque un punto en cada esquina o cambio de rumbo.',
  },
  {
    kind: 'plot',
    label: 'Lote',
    shape: 'Polygon',
    icon: 'grid',
    needsPlot: true,
    hint: 'Marque las esquinas del lote. Su área reemplaza la que se escribió a mano.',
  },
  {
    kind: 'water_source',
    label: 'Fuente de agua',
    shape: 'Point',
    icon: 'waves',
    hint: 'Párese junto al pozo, el tanque o la toma y marque un punto.',
  },
  {
    kind: 'main_line',
    label: 'Tubería principal',
    shape: 'LineString',
    icon: 'drop',
    hint: 'Siga la tubería desde la fuente y marque cada cambio de dirección.',
  },
  {
    kind: 'lateral_line',
    label: 'Lateral',
    shape: 'LineString',
    icon: 'rain',
    hint: 'Marque el inicio y el final de la manguera o el lateral de goteo.',
  },
  {
    kind: 'valve',
    label: 'Válvula',
    shape: 'Point',
    icon: 'valve',
    hint: 'Párese sobre la válvula y marque un punto.',
  },
  {
    kind: 'tree_row',
    label: 'Hilera',
    shape: 'LineString',
    icon: 'trees',
    spacing: true,
    hint: 'Marque el primer y el último árbol de la hilera. Con la distancia entre árboles se cuentan los que caben.',
  },
  {
    kind: 'tree',
    label: 'Árbol',
    shape: 'Point',
    icon: 'leaf',
    hint: 'Un árbol que importa por sí solo (enfermo, de muestra). Párese junto al tronco.',
  },
  {
    kind: 'node_site',
    label: 'Sitio de nodo',
    shape: 'Point',
    icon: 'chip',
    node: true,
    hint: 'Donde está o va a ir un nodo de sensores. Si ya está registrado, elíjalo: el mapa lo pone aquí.',
  },
  {
    kind: 'landmark',
    label: 'Referencia',
    shape: 'Point',
    icon: 'pin',
    hint: 'Casa, portón, quebrada o roca que ayude a ubicarse en el mapa.',
  },
];

const BY_KIND = new Map(FEATURE_KINDS.map((item) => [item.kind, item]));

/**
 * El tipo con su nombre en español. Un tipo que la web no conoce (la API agregó uno) se
 * muestra con su clave y como punto, para no romper la lista.
 *
 * @param {string} kind
 * @returns {FeatureKind}
 */
export function kindOf(kind) {
  return BY_KIND.get(kind) ?? { kind, label: kind, shape: 'Point', icon: 'pin', hint: '' };
}
