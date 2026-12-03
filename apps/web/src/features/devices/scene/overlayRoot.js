import { createRoot } from 'react-dom/client';

/**
 * Capa HTML encima del lienzo 3D, con su propia raíz de React: lo que va dentro del `<Canvas>`
 * lo pinta el renderizador de three, que no sabe pintar HTML.
 *
 * Al quitarla, la raíz se desmonta después de que React termina lo que está pintando. Si se
 * desmonta en el momento (como hace drei `<Html>`), React avisa «Attempted to synchronously
 * unmount a root while React was already rendering»: pasaba al abrir el panel (StrictMode
 * monta y desmonta cada efecto), al apagar las etiquetas y al salir del panel.
 *
 * @param {HTMLElement} target Donde se agrega la capa.
 * @param {number} zIndex
 * @returns {{
 *   element: HTMLDivElement,
 *   render: (node: import('react').ReactNode) => void,
 *   dispose: () => void,
 * }}
 */
export function mountOverlay(target, zIndex) {
  const element = document.createElement('div');
  element.style.cssText = `position:absolute;top:0;left:0;z-index:${zIndex};`;
  target.appendChild(element);
  const root = createRoot(element);
  return {
    element,
    render: (node) => root.render(node),
    dispose: () => {
      element.remove();
      setTimeout(() => root.unmount(), 0);
    },
  };
}
