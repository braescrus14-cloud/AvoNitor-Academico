import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { HeroVideo } from './HeroVideo';

// React avisa si `act` se usa fuera de un entorno de pruebas declarado.
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** Duración del video de la portada, en segundos. */
const VIDEO_DURATION_S = 84;

/** jsdom no trae `IntersectionObserver` (lo usa `useInView`): uno que nunca avisa. */
class SilentIntersectionObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

describe('HeroVideo', () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    vi.stubGlobal('IntersectionObserver', SilentIntersectionObserver);
    // jsdom no reproduce video: se simula uno que ya leyó su duración.
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue();
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
    vi.spyOn(HTMLMediaElement.prototype, 'readyState', 'get').mockReturnValue(
      HTMLMediaElement.HAVE_METADATA,
    );
    vi.spyOn(HTMLMediaElement.prototype, 'duration', 'get').mockReturnValue(VIDEO_DURATION_S);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('muestra la duración aunque el video la haya leído antes de montarse', async () => {
    // Sin `loadedmetadata`: es lo que pasa cuando la página se arma en diferido.
    await act(async () => root.render(<HeroVideo />));

    expect(container.querySelector('.hero-video__time').textContent).toBe('0:00 / 1:24');
  });
});
