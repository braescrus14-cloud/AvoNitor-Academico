import { kitStyleOf } from '@/lib/nodeKit';

import { NODE_PARTS } from './nodeParts';
import { NODE_KIT_BODY, NODE_KIT_VIEWBOX } from './nodeKitSvg';
import '../../landing/figure-palette.css';
import './node-kit.css';

const PART_KEYS = new Set(NODE_PARTS.map((part) => part.key));

/**
 * El kit de un nodo en grande, con sus piezas para tocar: la pieza elegida queda nítida y el
 * resto se atenúa. La figura va en línea (no como símbolo) para saber qué pieza se tocó; la
 * lista de piezas de la ficha hace lo mismo con teclado y lector de pantalla.
 *
 * @param {{
 *   state: ReturnType<typeof import('@/lib/nodeKit').kitStateOf>,
 *   part: string,
 *   onPart: (part: string) => void,
 *   label: string,
 * }} props
 */
export function NodeKitInteractive({ state, part, onPart, label }) {
  function pick(event) {
    const spot = event.target.closest('[data-hotspot]')?.dataset.hotspot;
    if (PART_KEYS.has(spot)) onPart(spot);
  }

  return (
    // La figura es un atajo con el ratón o el dedo: la misma elección está en la lista de
    // piezas, que es la que se usa con teclado.
    <div
      className="node-kit node-kit--interactive anatomy-figure"
      style={kitStyleOf(state)}
      data-status={state.status}
      data-spot={part}
      onClick={pick}
    >
      <svg
        className="iso-svg"
        viewBox={NODE_KIT_VIEWBOX}
        role="img"
        aria-label={label}
        dangerouslySetInnerHTML={{ __html: NODE_KIT_BODY }}
      />
    </div>
  );
}
