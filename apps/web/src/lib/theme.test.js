import { afterEach, describe, expect, it, vi } from 'vitest';

import {
  currentTheme,
  readStoredTheme,
  resolveTheme,
  setTheme,
  subscribeTheme,
  THEME_STORAGE_KEY,
} from './theme';

afterEach(() => {
  vi.restoreAllMocks();
  window.localStorage.clear();
  delete document.documentElement.dataset.theme;
});

describe('resolveTheme', () => {
  it('manda el modo que eligió la persona sobre el del sistema', () => {
    expect(resolveTheme('light', true)).toBe('light');
    expect(resolveTheme('dark', false)).toBe('dark');
  });

  it('sin elección, o con un valor desconocido, sigue al sistema', () => {
    expect(resolveTheme(null, true)).toBe('dark');
    expect(resolveTheme('sepia', false)).toBe('light');
  });
});

describe('readStoredTheme', () => {
  it('descarta un valor guardado que no es un modo', () => {
    window.localStorage.setItem(THEME_STORAGE_KEY, 'sepia');
    expect(readStoredTheme()).toBeNull();
  });

  it('con el almacenamiento bloqueado sigue al sistema y lo avisa', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('bloqueado');
    });
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    expect(readStoredTheme()).toBeNull();
    expect(warn).toHaveBeenCalled();
  });
});

describe('setTheme', () => {
  it('pinta el modo, lo recuerda y avisa a quien escucha', async () => {
    const listener = vi.fn();
    const unsubscribe = subscribeTheme(listener);
    setTheme('dark');
    expect(currentTheme()).toBe('dark');
    expect(window.localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark');
    // MutationObserver avisa en una microtarea.
    await Promise.resolve();
    expect(listener).toHaveBeenCalled();
    unsubscribe();
  });
});
