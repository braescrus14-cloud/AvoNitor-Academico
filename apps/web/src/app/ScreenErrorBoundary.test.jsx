import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ScreenErrorBoundary } from './ScreenErrorBoundary';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

function Broken({ fail }) {
  if (fail) throw new TypeError("Cannot read properties of undefined (reading 'map')");
  return <p>Pantalla de riego</p>;
}

describe('ScreenErrorBoundary', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    // El error se registra a propósito; se silencia solo en la salida de la prueba.
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    vi.restoreAllMocks();
  });

  function render(element) {
    act(() => root.render(element));
  }

  it('muestra un aviso en vez de dejar la pantalla en blanco y registra el error', () => {
    render(
      <ScreenErrorBoundary resetKey="/riego">
        <Broken fail />
      </ScreenErrorBoundary>,
    );
    expect(container.querySelector('[role="alert"]').textContent).toContain(
      'Esta pantalla tuvo un problema.',
    );
    expect(container.textContent).toContain('Reintentar');
    expect(console.error).toHaveBeenCalledWith(
      'Error al pintar la pantalla',
      expect.any(TypeError),
      expect.any(String),
    );
  });

  it('al ir a otra ruta vuelve a pintar la pantalla', () => {
    render(
      <ScreenErrorBoundary resetKey="/riego">
        <Broken fail />
      </ScreenErrorBoundary>,
    );
    render(
      <ScreenErrorBoundary resetKey="/alertas">
        <Broken fail={false} />
      </ScreenErrorBoundary>,
    );
    expect(container.querySelector('[role="alert"]')).toBeNull();
    expect(container.textContent).toBe('Pantalla de riego');
  });

  it('si falló la descarga del código pide recargar', () => {
    function Stale() {
      throw new TypeError('Failed to fetch dynamically imported module: /assets/Riego.js');
    }
    render(
      <ScreenErrorBoundary resetKey="/riego">
        <Stale />
      </ScreenErrorBoundary>,
    );
    expect(container.textContent).toContain('Hay una versión nueva de AvoNitor.');
    expect(container.textContent).toContain('Recargar');
  });
});
