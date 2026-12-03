import { motion, useMotionValue, useMotionValueEvent } from 'motion/react';
import { useCallback, useEffect, useRef } from 'react';

import { Icon } from '@/components/ui/Icon';

import benchSvg from '../flow/bench.svg?raw';
import { lengthAt } from '../flow';
import '../figure-palette.css';
import '../flow/bench.css';

/**
 * Ruta del dato en pantalla, dónde queda cada estación y a qué largo de la ruta, tal como
 * los dejó el generador en el SVG (docs/marca/figuras/recorrido-dato).
 */
const GEOMETRY = JSON.parse(benchSvg.match(/data-geometry='([^']*)'/)[1]);
const [WIDTH, HEIGHT] = benchSvg
  .match(/viewBox="0 0 (\d+) (\d+)"/)
  .slice(1)
  .map(Number);
/** Lado del aviso de cada estación: donde la maqueta deja espacio libre. */
const SIGNAL_SIDES = ['above', 'above', 'below', 'below'];

/**
 * Enciende la estación activa: sus piezas pasan al tono `lit` del kit y sus partes vivas
 * (LED, notificación, tierra mojada) reciben `data-on`.
 */
function lightStation(root, activeIndex) {
  for (const element of root.querySelectorAll('[data-station]')) {
    const on = Number(element.dataset.station) === activeIndex;
    element.toggleAttribute('data-on', on);
    for (const solid of element.querySelectorAll('.iso-solid'))
      solid.toggleAttribute('data-lit', on);
  }
}

/**
 * Diagrama de «Cómo funciona»: una maqueta dibujada con el kit de /anatomy (el bloque de
 * tierra con el nodo, la electroválvula, el router con el servidor del modelo y el
 * celular). Un pulso recorre los cables reales y, entre antenas, el aire, hasta la estación
 * de `position` (0 en la primera, `n - 1` en la última); cada estación se enciende al
 * recibirlo, con el aviso que muestra la app en ese paso.
 *
 * @param {{
 *   steps: (typeof import('../content').STEPS)[number][],
 *   activeIndex: number,
 *   position: import('motion/react').MotionValue<number>,
 * }} props
 */
export function FlowDiagram({ steps, activeIndex, position }) {
  const figureRef = useRef(null);
  const routeRef = useRef(null);
  const pulseRef = useRef(null);
  const trail = useMotionValue(0);

  // El pulso y la estela se mueven en el DOM directamente: React no vuelve a pintar en cada
  // cuadro de la animación.
  const place = useCallback(
    (value) => {
      const route = routeRef.current;
      const pulse = pulseRef.current;
      if (!route || !pulse) return;
      const length = lengthAt(value, GEOMETRY.lengths);
      const point = route.getPointAtLength(length);
      pulse.setAttribute('transform', `translate(${point.x} ${point.y})`);
      trail.set(length / route.getTotalLength());
    },
    [trail],
  );
  useMotionValueEvent(position, 'change', place);
  // Primera posición, antes de que el pulso se mueva.
  useEffect(() => place(position.get()), [place, position]);

  useEffect(() => lightStation(figureRef.current, activeIndex), [activeIndex]);

  const [startX, startY] = GEOMETRY.stations[0];
  return (
    <div className="flow-diagram flow-bench anatomy-figure">
      <div
        ref={figureRef}
        className="flow-bench__figure"
        // El SVG lo genera el repositorio (build.mjs), no llega de afuera.
        dangerouslySetInnerHTML={{ __html: benchSvg }}
      />
      <svg className="flow-bench__overlay" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} aria-hidden="true">
        <path ref={routeRef} d={GEOMETRY.route} className="flow-diagram__route" />
        <motion.path
          d={GEOMETRY.route}
          className="flow-diagram__trail"
          style={{ pathLength: trail }}
        />
        <g ref={pulseRef} transform={`translate(${startX} ${startY})`}>
          <circle r="11" className="flow-diagram__halo" />
          <circle r="3.6" className="flow-diagram__pulse" />
        </g>
      </svg>
      {steps.map((step, index) => (
        <span
          key={step.title}
          className={`flow-signal flow-signal--${SIGNAL_SIDES[index]}${index === activeIndex ? ' is-active' : ''}`}
          style={{
            left: `${(GEOMETRY.stations[index][0] / WIDTH) * 100}%`,
            top: `${(GEOMETRY.stations[index][1] / HEIGHT) * 100}%`,
          }}
          aria-hidden={index !== activeIndex}
        >
          <Icon name={step.icon} size={16} />
          {step.signal}
        </span>
      ))}
    </div>
  );
}
