import { createContext, useContext } from 'react';

/**
 * Estado compartido de la consola de la finca: el mapa 3D, los paneles y la línea de tiempo
 * leen y cambian lo mismo (nodo elegido, capas, vista, instante que se está mirando). Lo
 * provee `app/ConsoleProvider.jsx`.
 */
export const ConsoleContext = createContext(null);

/**
 * @typedef {{
 *   range: string,
 *   live: boolean,
 *   at: number,
 *   playing: boolean,
 *   speed: number,
 * }} TimelineState `at` es el instante que se muestra (ms); en vivo es la hora actual.
 */

/**
 * @returns {{
 *   selectedNodeId: string | null,
 *   selectNode: (nodeId: string | null, options?: { focus?: boolean }) => void,
 *   focusRequest: { nodeId: string, nonce: number } | null,
 *   layers: Record<string, { on: boolean, opacity: number }>,
 *   toggleLayer: (key: string) => void,
 *   setLayerOpacity: (key: string, opacity: number) => void,
 *   view: '3d' | '2d',
 *   setView: (view: '3d' | '2d') => void,
 *   nodeView: string | null,
 *   openNodeView: (nodeId: string) => void,
 *   closeNodeView: () => void,
 *   timeline: TimelineState,
 *   setRange: (range: string) => void,
 *   seek: (at: number) => void,
 *   goLive: () => void,
 *   togglePlay: () => void,
 *   setSpeed: (speed: number) => void,
 * }}
 */
export function useConsole() {
  const value = useContext(ConsoleContext);
  if (!value) throw new Error('useConsole se usa fuera de ConsoleProvider');
  return value;
}
