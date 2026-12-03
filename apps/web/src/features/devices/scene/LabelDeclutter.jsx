import { useFrame } from '@react-three/fiber';
import { useRef } from 'react';

import { LABEL_GAP_PX, labelLifts } from './labelLayout';

/** Cada cuánto se revisan las etiquetas (s): basta para seguir a la cámara sin gastar. */
const CHECK_EVERY_S = 0.25;

/**
 * Evita que las etiquetas de los nodos se tapen (dos nodos cercanos, o la cámara de lado).
 * Las etiquetas son HTML encima del lienzo (`SceneHtml`): aquí se miden y se sube la que
 * choca con `translate`, sin volver a pintar la escena ni los componentes.
 */
export function LabelDeclutter() {
  const lastCheck = useRef(-Infinity);

  useFrame(({ clock, events, gl }) => {
    if (clock.elapsedTime - lastCheck.current < CHECK_EVERY_S) return;
    lastCheck.current = clock.elapsedTime;
    // SceneHtml pone las etiquetas en el elemento que recibe los eventos (`.stage__canvas`), que
    // no es el padre directo del lienzo.
    const container = events.connected ?? gl.domElement.parentElement;
    if (!container) return;
    const labels = [...container.querySelectorAll('.scene-label')];
    // Se mide en su sitio, sin lo que ya subió, para que la cuenta no dependa de la anterior.
    const rects = labels.map((element) => {
      const rect = element.getBoundingClientRect();
      const lifted = Number(element.dataset.liftPx ?? 0);
      return { left: rect.left, top: rect.top + lifted, width: rect.width, height: rect.height };
    });
    labelLifts(rects).forEach((lift, index) => {
      const element = labels[index];
      const liftPx = lift * (rects[index].height + LABEL_GAP_PX);
      if (Number(element.dataset.liftPx ?? 0) === liftPx) return;
      element.dataset.liftPx = String(liftPx);
      element.style.translate = liftPx ? `0 ${-liftPx}px` : '';
    });
  });

  return null;
}
