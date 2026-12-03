import { NODE_KIT_BODY, NODE_KIT_SYMBOL, NODE_KIT_VIEWBOX } from './nodeKitSvg';
import '../../landing/figure-palette.css';
import './node-kit.css';

/**
 * Define una sola vez, oculto, el dibujo del kit del nodo como símbolo SVG. Cada tarjeta lo
 * reusa con `<use>` (`NodeKitFigure`) y le pasa su estado por variables CSS, así la página no
 * repite cientos de trazos por nodo. Va una vez por página, antes de las figuras.
 */
export function NodeKitSprite() {
  return (
    <svg className="node-kit-sprite iso-svg" aria-hidden="true" focusable="false">
      <symbol
        id={NODE_KIT_SYMBOL}
        viewBox={NODE_KIT_VIEWBOX}
        dangerouslySetInnerHTML={{ __html: NODE_KIT_BODY }}
      />
    </svg>
  );
}
