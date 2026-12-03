import { kitStyleOf } from '@/lib/nodeKit';

import { NODE_KIT_FRAME, NODE_KIT_SYMBOL } from './nodeKitSvg';

/**
 * El kit de un nodo dibujado con su estado: LED de conexión, agua en los vidrios hasta la
 * humedad del suelo y tierra mojada si está regando. Necesita `NodeKitSprite` en la página.
 *
 * @param {{
 *   state: ReturnType<typeof import('@/lib/nodeKit').kitStateOf>,
 *   label: string,
 *   className?: string,
 * }} props `label` describe el estado para lectores de pantalla.
 */
export function NodeKitFigure({ state, label, className = '' }) {
  return (
    <div
      className={`node-kit anatomy-figure ${className}`.trim()}
      style={kitStyleOf(state)}
      data-status={state.status}
    >
      <svg viewBox={NODE_KIT_FRAME} role="img" aria-label={label}>
        <use href={`#${NODE_KIT_SYMBOL}`} />
      </svg>
    </div>
  );
}
