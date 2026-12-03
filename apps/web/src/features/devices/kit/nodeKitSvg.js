/**
 * El SVG del kit del nodo que genera `docs/marca/figuras/kit-nodo/build.mjs`, listo para
 * usarse como símbolo: su id, su encuadre y el dibujo sin la etiqueta `<svg>` exterior.
 */
import kitSvg from './node-kit.svg?raw';

/** Id del símbolo que reusan todas las figuras del kit de la página. */
export const NODE_KIT_SYMBOL = 'node-kit-figure';
/** Encuadre de la figura, el mismo del SVG generado: va en el símbolo. */
export const NODE_KIT_VIEWBOX = kitSvg.match(/viewBox="([^"]*)"/)[1];
/**
 * Encuadre de cada figura que usa el símbolo: empieza en 0,0 porque `<use>` coloca el
 * símbolo en el origen y lo estira a su viewBox.
 */
export const NODE_KIT_FRAME = `0 0 ${NODE_KIT_VIEWBOX.split(' ').slice(2).join(' ')}`;
/** Dibujo sin la etiqueta `<svg>` exterior: va dentro del símbolo. */
export const NODE_KIT_BODY = kitSvg.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '');
