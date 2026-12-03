import { useFrame, useThree } from '@react-three/fiber';
import { useLayoutEffect, useRef } from 'react';
import { Vector3 } from 'three';

import { mountOverlay } from './overlayRoot';

const projected = new Vector3();

/**
 * HTML que sigue a un punto de la escena (etiquetas de nodos, lotes y tanque), centrado sobre
 * él. Hace lo que se usaba de drei `<Html center>`, pero quita su capa sin el aviso de React
 * al desmontar (ver `overlayRoot.js`). Se oculta si el punto queda detrás de la cámara.
 *
 * @param {{
 *   position: [number, number, number],
 *   zIndex?: number,
 *   children: import('react').ReactNode,
 * }} props `zIndex`: las etiquetas de nodo van encima de las de lote.
 */
export function SceneHtml({ position, zIndex = 0, children }) {
  const group = useRef(null);
  const overlay = useRef(null);
  const lastTransform = useRef('');
  const { gl, events } = useThree();

  useLayoutEffect(() => {
    // Mismo sitio que usaba drei: el elemento que recibe los eventos (`.stage__canvas`).
    const target = events.connected ?? gl.domElement.parentElement;
    overlay.current = mountOverlay(target, zIndex);
    lastTransform.current = '';
    return () => {
      overlay.current.dispose();
      overlay.current = null;
    };
  }, [events.connected, gl, zIndex]);

  useLayoutEffect(() => {
    overlay.current?.render(<div style={{ transform: 'translate(-50%, -50%)' }}>{children}</div>);
  });

  useFrame(({ camera, size }) => {
    if (!overlay.current || !group.current) return;
    projected.setFromMatrixPosition(group.current.matrixWorld).project(camera);
    const behind = projected.z > 1 || projected.z < -1;
    const x = ((projected.x + 1) / 2) * size.width;
    const y = ((1 - projected.y) / 2) * size.height;
    const transform = behind ? 'none' : `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
    // Solo se escribe si cambió: con la cámara quieta no se toca el DOM.
    if (transform === lastTransform.current) return;
    lastTransform.current = transform;
    overlay.current.element.style.display = behind ? 'none' : '';
    overlay.current.element.style.transform = transform;
  });

  return <group ref={group} position={position} />;
}
