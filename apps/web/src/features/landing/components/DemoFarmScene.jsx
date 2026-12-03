import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { formatNumber } from '@/lib/format';

/**
 * Filas de árboles de la ilustración, de la más lejana a la más cercana: cada una es una
 * recta `y = baseY + slope · x` sobre una colina, con árboles cada `step` px de radio `r`.
 */
const TREE_ROWS = [
  { baseY: 228, slope: -0.06, step: 34, offset: 14, r: 7 },
  { baseY: 262, slope: -0.07, step: 40, offset: 30, r: 9 },
  { baseY: 300, slope: -0.08, step: 46, offset: 8, r: 11 },
  { baseY: 345, slope: -0.09, step: 54, offset: 34, r: 13 },
  { baseY: 398, slope: -0.1, step: 62, offset: 12, r: 15 },
];
const SCENE_WIDTH = 600;
const SCENE_HEIGHT = 440;

/** Posición de cada árbol, calculada una vez: el dibujo es fijo. */
const TREES = TREE_ROWS.map((row) =>
  Array.from({ length: Math.ceil((SCENE_WIDTH - row.offset) / row.step) }, (_, index) => {
    const x = row.offset + index * row.step;
    return { x, y: row.baseY + row.slope * x, r: row.r, light: index % 2 === 0 };
  }),
);

/** Dónde se dibuja cada nodo de la simulación (por orden): base del poste y altura. */
const NODE_SPOTS = [
  { x: 170, y: 362, height: 44 },
  { x: 440, y: 336, height: 44 },
];
/** Punto del cielo hacia donde viajan las lecturas (el servidor). */
const HUB = { x: 300, y: 56 };
/** Puntos de la tubería donde gotea el riego. */
const DRIPS = [
  { x: 380, y: 349 },
  { x: 470, y: 337 },
  { x: 540, y: 327 },
];
/**
 * Humedad del suelo con la que el lote se pinta seco o empapado. Solo sirve para dibujar
 * el color de la mancha; no dice si el suelo está bien o mal.
 */
const SOIL_PAINT_RANGE_PCT = [15, 60];

/** Porcentaje de «suelo húmedo» en la mezcla de color de la mancha del lote. */
function wetMix(soil) {
  const [dry, wet] = SOIL_PAINT_RANGE_PCT;
  return Math.round(Math.min(1, Math.max(0, (soil - dry) / (wet - dry))) * 100);
}

const formatSoil = (value) => formatNumber(value, 1);

function TreeRow({ trees }) {
  return trees.map((tree) => (
    <g key={tree.x}>
      <ellipse
        className="scene-tree__shadow"
        cx={tree.x + tree.r * 0.3}
        cy={tree.y + tree.r * 0.9}
        rx={tree.r}
        ry={tree.r * 0.35}
      />
      <circle
        className={tree.light ? 'scene-tree scene-tree--light' : 'scene-tree'}
        cx={tree.x}
        cy={tree.y}
        r={tree.r}
      />
    </g>
  ));
}

/** Etiqueta de un nodo sobre la ilustración: nombre, humedad del suelo y estado escrito. */
function NodeTag({ node, spot }) {
  const state = !node.online ? 'Sin conexión' : node.irrigating ? 'Regando' : 'En línea';
  return (
    <span
      className={`scene-tag${node.online ? '' : ' is-offline'}${node.irrigating ? ' is-irrigating' : ''}`}
      style={{
        left: `${(spot.x / SCENE_WIDTH) * 100}%`,
        top: `${((spot.y - spot.height) / SCENE_HEIGHT) * 100}%`,
      }}
    >
      <strong>{node.name}</strong>
      <span>
        {typeof node.soil === 'number' ? (
          <>
            <AnimatedNumber value={node.soil} format={formatSoil} /> %
          </>
        ) : (
          'Sin dato'
        )}
        {' · '}
        {state}
      </span>
    </span>
  );
}

/**
 * Ilustración de la finca de demostración: un aguacatal en colinas con los nodos de la simulación. La
 * mancha de cada lote toma el color de su humedad del suelo, cada nodo late al llegar una
 * lectura y el agua corre por la tubería solo mientras una válvula está abierta.
 *
 * @param {{
 *   nodes: { node_id: string, name: string, online: boolean, irrigating: boolean, soil: number | null }[],
 *   pulseKey?: number,
 * }} props `nodes` en el formato de `nodeSnapshots`; `pulseKey` cambia con cada dato nuevo.
 */
export function DemoFarmScene({ nodes, pulseKey }) {
  const placed = nodes.slice(0, NODE_SPOTS.length).map((node, index) => ({
    node,
    spot: NODE_SPOTS[index],
  }));
  const irrigating = nodes.some((node) => node.irrigating);

  return (
    <figure className={irrigating ? 'farm-sketch is-irrigating' : 'farm-sketch'}>
      <svg
        className="farm-sketch__art"
        viewBox={`0 0 ${SCENE_WIDTH} ${SCENE_HEIGHT}`}
        aria-hidden="true"
      >
        <circle className="scene-sun__glow" cx="520" cy="72" r="46" />
        <circle className="scene-sun" cx="520" cy="72" r="24" />

        <path
          className="scene-hill scene-hill--far"
          d="M0 210 C 110 160 230 180 330 150 S 520 100 600 120 V440 H0Z"
        />
        <TreeRow trees={TREES[0]} />
        <path
          className="scene-hill scene-hill--mid"
          d="M0 270 C 150 225 300 255 430 215 S 560 190 600 196 V440 H0Z"
        />
        <TreeRow trees={TREES[1]} />
        <TreeRow trees={TREES[2]} />
        <path
          className="scene-hill scene-hill--near"
          d="M0 340 C 170 300 360 335 600 285 V440 H0Z"
        />
        {placed.map(({ node, spot }) => (
          <ellipse
            key={node.node_id}
            className={node.online ? 'scene-soil' : 'scene-soil is-offline'}
            cx={spot.x}
            cy={spot.y + 4}
            rx="120"
            ry="30"
            style={
              typeof node.soil === 'number' ? { '--soil-wet': `${wetMix(node.soil)}%` } : undefined
            }
          />
        ))}
        <TreeRow trees={TREES[3]} />

        <path className="scene-pipe" d="M10 378 C 180 346 380 366 590 322" />
        <path className="scene-pipe scene-pipe--flow" d="M10 378 C 180 346 380 366 590 322" />
        <g className="scene-drips">
          {DRIPS.map((drip, index) => (
            <circle
              key={drip.x}
              className="scene-drip"
              cx={drip.x}
              cy={drip.y}
              r="3"
              style={{ animationDelay: `${index * 0.4}s` }}
            />
          ))}
        </g>
        <TreeRow trees={TREES[4]} />

        <circle className="scene-hub__ring" cx={HUB.x} cy={HUB.y} r="16" />
        <circle className="scene-hub" cx={HUB.x} cy={HUB.y} r="7" />
        {placed.map(({ node, spot }) => {
          const headY = spot.y - spot.height;
          return (
            <g key={node.node_id} className={node.online ? undefined : 'is-offline'}>
              {node.online && (
                <path
                  className="scene-signal"
                  d={`M${spot.x} ${headY} Q ${(spot.x + HUB.x) / 2} ${headY - 140} ${HUB.x} ${HUB.y}`}
                />
              )}
              <line className="scene-node__pole" x1={spot.x} y1={spot.y} x2={spot.x} y2={headY} />
              {node.online && (
                // La clave cambia con cada lectura: la onda vuelve a salir.
                <circle
                  key={pulseKey}
                  className="scene-node__pulse"
                  cx={spot.x}
                  cy={headY}
                  r="10"
                />
              )}
              <circle className="scene-node" cx={spot.x} cy={headY} r="7" />
            </g>
          );
        })}
      </svg>

      <div className="farm-sketch__tags" aria-hidden="true">
        {placed.map(({ node, spot }) => (
          <NodeTag key={node.node_id} node={node} spot={spot} />
        ))}
      </div>
      <figcaption className="visually-hidden">
        Ilustración de un aguacatal con los nodos de la simulación:
        {nodes
          .map((node) =>
            node.online
              ? ` ${node.name}, suelo al ${formatSoil(node.soil ?? 0)} %${node.irrigating ? ', regando' : ''}`
              : ` ${node.name}, sin conexión`,
          )
          .join(';')}
        .
      </figcaption>
    </figure>
  );
}
