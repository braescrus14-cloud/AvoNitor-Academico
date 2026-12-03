import { act, useLayoutEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { mountOverlay } from './overlayRoot';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

/** Como una etiqueta del mapa: abre su capa al montarse y la quita al desmontarse. */
function Label({ target, text }) {
  useLayoutEffect(() => {
    const overlay = mountOverlay(target, 5);
    overlay.render(<span className="scene-tag">{text}</span>);
    return overlay.dispose;
  }, [target, text]);
  return null;
}

describe('mountOverlay', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it('quita la etiqueta sin desmontar su raíz en medio del render de React', () => {
    vi.useFakeTimers();
    const error = vi.spyOn(console, 'error').mockImplementation(() => {});
    const target = document.createElement('div');
    const root = createRoot(document.createElement('div'));
    act(() => root.render(<Label target={target} text="Tanque" />));
    expect(target.textContent).toBe('Tanque');

    act(() => root.render(null));
    act(() => vi.runAllTimers());
    expect(target.childElementCount).toBe(0);
    const messages = error.mock.calls.map((call) => String(call[0]));
    expect(messages.filter((message) => message.includes('synchronously unmount'))).toEqual([]);
    act(() => root.unmount());
  });
});
