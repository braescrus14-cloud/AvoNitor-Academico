import { geometryOf } from '../capture';
import { kindOf } from '../kinds';
import { frameAround, pathOf, planProjection, positionsOf, scaleBar } from '../plan';

const WIDTH = 400;
const HEIGHT = 300;
const PAD = 24;
// Franja bajo el plano para la barra de escala, así nunca tapa una figura.
const SCALE_STRIP = 28;
const POINT_RADIUS = 5;
/**
 * Al marcar tocando el plano, se ven al menos 200 m alrededor de la finca: cabe una finca
 * pequeña completa y los puntos tocados dentro no cambian el encuadre.
 */
const PICK_HALF_SPAN_M = 100;

/**
 * Plano en planta de lo levantado, con el norte arriba y una barra de escala. Dibuja los
 * elementos guardados, los puntos que se están marcando y la posición actual del celular. No
 * es un mapa con fondo: sirve para ver que las figuras tienen sentido mientras se camina.
 *
 * Con `onPick`, tocar el plano agrega un punto ahí: así se dibuja o se corrige el terreno sin
 * caminarlo (en las pruebas del 23/11 no se pudo modificar el terreno desde el computador).
 * Para marcar, el encuadre incluye 200 m alrededor de `anchor` (la ubicación de la finca):
 * así no se mueve con cada punto y, sin nada levantado, el plano se centra en la finca.
 *
 * @param {{
 *   features: object[],
 *   draft: { shape: string, points: import('../capture').Sample[] },
 *   position: import('../capture').Sample | null,
 *   selectedId?: string | null,
 *   anchor?: [number, number] | null,
 *   onPick?: (point: import('../capture').Sample) => void,
 * }} props `anchor`: `[lon, lat]` de la finca.
 */
export function SurveyPlan({ features, draft, position, selectedId, anchor, onPick }) {
  const draftShape = draft.points.length > 1 ? draft.shape : 'Point';
  const draftGeometry = draft.points.length ? geometryOf(draftShape, draft.points) : null;
  const positions = [
    ...features.flatMap((feature) => positionsOf(feature.geometry)),
    ...draft.points.map((point) => [point.lon, point.lat]),
    ...(position ? [[position.lon, position.lat]] : []),
  ];
  // Sin marcar a mano, el encuadre sigue a lo levantado; marcando, incluye el marco fijo.
  const frame = onPick && anchor ? frameAround(anchor, PICK_HALF_SPAN_M) : [];
  const plan = planProjection([...positions, ...frame], WIDTH, HEIGHT, PAD);

  if (!plan) {
    return (
      <div className="survey-plan survey-plan--empty">
        <p className="muted">El plano aparece con el primer punto o al encender el GPS.</p>
      </div>
    );
  }
  const { project, unproject, metersPerPx } = plan;

  /** Del toque en pantalla al punto del plano, y de ahí a la coordenada. */
  function pick(event) {
    const svg = event.currentTarget;
    const matrix = svg.getScreenCTM();
    if (!matrix) return;
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    // La franja de la barra de escala no es terreno.
    if (point.y > HEIGHT) return;
    const [lon, lat] = unproject([point.x, point.y]);
    onPick({ lon, lat, accuracy_m: null });
  }

  const scale = scaleBar(metersPerPx, WIDTH);
  // Polígonos debajo, luego líneas y encima los puntos, para que nada quede tapado.
  const order = { Polygon: 0, LineString: 1, Point: 2 };
  const sorted = [...features].sort((a, b) => order[a.geometry.type] - order[b.geometry.type]);

  return (
    <svg
      className={onPick ? 'survey-plan survey-plan--pickable' : 'survey-plan'}
      viewBox={`0 0 ${WIDTH} ${HEIGHT + SCALE_STRIP}`}
      role="img"
      aria-label={`Plano de lo levantado: ${features.length} elementos`}
      onClick={onPick ? pick : undefined}
    >
      {sorted.map((feature) => (
        <Shape
          key={feature.id}
          geometry={feature.geometry}
          project={project}
          className={`survey-plan__feature survey-plan__feature--${feature.kind}${
            feature.id === selectedId ? ' is-selected' : ''
          }`}
          title={`${kindOf(feature.kind).label}${feature.name ? `: ${feature.name}` : ''}`}
        />
      ))}
      {draftGeometry && (
        <>
          <Shape geometry={draftGeometry} project={project} className="survey-plan__draft" />
          {draft.points.map((point, index) => {
            const [x, y] = project([point.lon, point.lat]);
            return <circle key={index} cx={x} cy={y} r={3} className="survey-plan__vertex" />;
          })}
        </>
      )}
      {position && <Position position={position} project={project} metersPerPx={metersPerPx} />}
      <g className="survey-plan__scale" transform={`translate(${PAD} ${HEIGHT + SCALE_STRIP / 2})`}>
        <path d={`M0 -4 V0 H${scale.px.toFixed(1)} V-4`} />
        <text x={scale.px / 2} y={-6} textAnchor="middle">
          {scale.meters} m
        </text>
      </g>
      <g className="survey-plan__north" transform={`translate(${WIDTH - PAD} ${PAD})`}>
        <path d="M0 -10 L5 4 L0 1 L-5 4 Z" />
        <text y={16} textAnchor="middle">
          N
        </text>
      </g>
    </svg>
  );
}

function Shape({ geometry, project, className, title }) {
  if (geometry.type === 'Point') {
    const [x, y] = project(geometry.coordinates);
    return (
      <circle cx={x} cy={y} r={POINT_RADIUS} className={className}>
        {title && <title>{title}</title>}
      </circle>
    );
  }
  return (
    <path d={pathOf(geometry, project)} className={className}>
      {title && <title>{title}</title>}
    </path>
  );
}

/** El celular: un punto y un círculo del tamaño de la precisión del GPS. */
function Position({ position, project, metersPerPx }) {
  const [x, y] = project([position.lon, position.lat]);
  const radius = position.accuracy_m ? position.accuracy_m / metersPerPx : 0;
  return (
    <g className="survey-plan__position">
      {radius > POINT_RADIUS && <circle cx={x} cy={y} r={radius} className="is-halo" />}
      <circle cx={x} cy={y} r={POINT_RADIUS} />
    </g>
  );
}
