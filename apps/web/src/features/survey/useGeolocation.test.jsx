import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { useGeolocation } from './useGeolocation';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

let result;
/** Componente mínimo que usa el hook y entrega lo que devuelve a la prueba. */
function Probe({ active, onResult = (value) => (result = value) }) {
  onResult(useGeolocation(active));
  return null;
}

const position = (accuracy, timestamp) => ({
  coords: { longitude: -73.05, latitude: 7.08, accuracy },
  timestamp,
});

describe('useGeolocation', () => {
  let root;
  let watch;
  const clearWatch = vi.fn();

  beforeEach(() => {
    Object.defineProperty(window, 'isSecureContext', { value: true, configurable: true });
    watch = {};
    Object.defineProperty(navigator, 'geolocation', {
      configurable: true,
      value: {
        watchPosition: vi.fn((onPosition, onError) => {
          Object.assign(watch, { onPosition, onError });
          return 7;
        }),
        clearWatch,
      },
    });
    root = createRoot(document.createElement('div'));
  });

  afterEach(() => act(() => root.unmount()));

  it('no pide la ubicación hasta que se enciende', () => {
    act(() => root.render(<Probe active={false} />));
    expect(result.status).toBe('off');
    expect(navigator.geolocation.watchPosition).not.toHaveBeenCalled();
  });

  it('guarda solo las lecturas de los últimos 10 s y deja de seguir al apagarse', () => {
    act(() => root.render(<Probe active />));
    expect(result.status).toBe('waiting');
    act(() => watch.onPosition(position(8, 1_000)));
    act(() => watch.onPosition(position(4, 12_000)));
    expect(result.status).toBe('ok');
    expect(result.samples).toEqual([{ lon: -73.05, lat: 7.08, accuracy_m: 4, at: 12_000 }]);
    act(() => root.render(<Probe active={false} />));
    expect(clearWatch).toHaveBeenCalledWith(7);
  });

  it('distingue el permiso negado de un GPS que no responde', () => {
    act(() => root.render(<Probe active />));
    act(() => watch.onError({ code: 1, message: 'denied' }));
    expect(result.status).toBe('denied');
    act(() => watch.onError({ code: 3, message: 'timeout' }));
    expect(result.status).toBe('unavailable');
  });

  it('sin HTTPS avisa en vez de pedir la ubicación', () => {
    Object.defineProperty(window, 'isSecureContext', { value: false, configurable: true });
    act(() => root.render(<Probe active />));
    expect(result.status).toBe('insecure');
    expect(navigator.geolocation.watchPosition).not.toHaveBeenCalled();
  });
});
