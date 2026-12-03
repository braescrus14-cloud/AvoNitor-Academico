import { describe, expect, it } from 'vitest';

import { isChunkLoadError } from './screenError';

describe('isChunkLoadError', () => {
  it.each([
    'Failed to fetch dynamically imported module: http://localhost/assets/AlertsPage-x1.js',
    'error loading dynamically imported module: http://localhost/assets/AlertsPage-x1.js',
    'Importing a module script failed.',
    'Unable to preload CSS for /assets/AlertsPage-x1.css',
  ])('reconoce la descarga fallida «%s»', (message) => {
    expect(isChunkLoadError(new TypeError(message))).toBe(true);
  });

  it('no confunde un error de la pantalla con uno de descarga', () => {
    expect(
      isChunkLoadError(new TypeError("Cannot read properties of undefined (reading 'map')")),
    ).toBe(false);
    expect(isChunkLoadError(undefined)).toBe(false);
  });
});
