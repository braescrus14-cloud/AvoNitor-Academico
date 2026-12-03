import { CameraControls } from '@react-three/drei';
import { useEffect } from 'react';

/** Vista inicial oblicua desde el suroeste, como una foto aérea de la finca. */
const OVERVIEW = { position: [-150, 120, 190], target: [0, 0, 0] };
/** Altura de la vista 2D (cenital) para que quepa toda la finca. */
const TOP_HEIGHT_M = 330;
const MAX_TILT_RAD = Math.PI / 2.15;

/**
 * Cámara del croquis: girar, inclinar y acercar con el mouse o con dos dedos; volar hasta un
 * nodo cuando se elige; vista 2D cenital; y la «vista del nodo», a la altura de los árboles.
 *
 * @param {{
 *   controlsRef: import('react').RefObject<any>,
 *   layout: ReturnType<typeof import('@/lib/farmLayout').buildFarmLayout>,
 *   focusRequest: { nodeId: string, nonce: number } | null,
 *   view: '3d' | '2d',
 *   nodeView: string | null,
 *   reduceMotion: boolean,
 * }} props `controlsRef` lo usan los botones del mapa (brújula, acercar, alejar).
 */
export function CameraRig({ controlsRef, layout, focusRequest, view, nodeView, reduceMotion }) {
  const animate = !reduceMotion;

  useEffect(() => {
    const controls = controlsRef.current;
    if (!controls) return;
    if (view === '2d') {
      controls.maxPolarAngle = 0;
      controls.setLookAt(0, TOP_HEIGHT_M, 0.01, 0, 0, 0, animate);
    } else {
      controls.maxPolarAngle = MAX_TILT_RAD;
      controls.setLookAt(...OVERVIEW.position, ...OVERVIEW.target, animate);
    }
  }, [view, controlsRef, animate]);

  useEffect(() => {
    const controls = controlsRef.current;
    const node = layout.nodes.find((item) => item.node_id === focusRequest?.nodeId);
    if (!controls || !node) return;
    if (view === '2d') {
      controls.setLookAt(
        node.x,
        TOP_HEIGHT_M / 2.5,
        node.z + 0.01,
        node.x,
        node.y,
        node.z,
        animate,
      );
    } else {
      controls.setLookAt(
        node.x - 32,
        node.y + 26,
        node.z + 42,
        node.x,
        node.y + 2,
        node.z,
        animate,
      );
    }
  }, [focusRequest, layout, view, controlsRef, animate]);

  useEffect(() => {
    const controls = controlsRef.current;
    const node = layout.nodes.find((item) => item.node_id === nodeView);
    if (!controls || !node) return;
    controls.maxPolarAngle = MAX_TILT_RAD;
    controls.setLookAt(node.x + 7, node.y + 2.4, node.z + 9, node.x, node.y + 2.2, node.z, animate);
  }, [nodeView, layout, controlsRef, animate]);

  return (
    <CameraControls
      ref={controlsRef}
      makeDefault
      minDistance={6}
      maxDistance={520}
      maxPolarAngle={MAX_TILT_RAD}
      smoothTime={0.6}
    />
  );
}
