import { afterEach, describe, expect, it, vi } from 'vitest';

import {
  clearSession,
  completePasswordChange,
  getSession,
  hasSession,
  passwordChangeRequired,
  saveSession,
  subscribeSession,
} from './session';

const STORAGE_KEY = 'avonitor.session';
const SESSION = {
  access_token: 'abc',
  user: { id: 1, name: 'Ana', email: 'a@b.co', role: 'farmer' },
};

describe('session', () => {
  afterEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('guarda solo el token y el usuario', () => {
    saveSession({ ...SESSION, refresh_token: 'no-se-guarda' });
    expect(JSON.parse(localStorage.getItem(STORAGE_KEY))).toEqual(SESSION);
    expect(getSession()).toEqual(SESSION);
  });

  it.each([
    ['ilegible', '{no es json'],
    ['nula', 'null'],
    ['sin token', '{"user":{"id":1}}'],
    ['con token vacío', '{"access_token":""}'],
  ])('descarta una sesión %s y borra la clave', (_case, raw) => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    localStorage.setItem(STORAGE_KEY, raw);
    expect(getSession()).toBeNull();
    expect(hasSession()).toBe(false);
    expect(localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it('avisa a los suscriptores al entrar y al salir', () => {
    const listener = vi.fn();
    const unsubscribe = subscribeSession(listener);
    saveSession(SESSION);
    clearSession();
    expect(listener).toHaveBeenCalledTimes(2);

    unsubscribe();
    saveSession(SESSION);
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it('avisa cuando otra pestaña cambia la sesión, pero no por otras claves', () => {
    const listener = vi.fn();
    const unsubscribe = subscribeSession(listener);
    window.dispatchEvent(new StorageEvent('storage', { key: 'avonitor-theme' }));
    expect(listener).not.toHaveBeenCalled();
    window.dispatchEvent(new StorageEvent('storage', { key: STORAGE_KEY }));
    expect(listener).toHaveBeenCalledTimes(1);
    unsubscribe();
  });

  it('recuerda la contraseña temporal hasta cambiarla, sin perder el token', () => {
    saveSession({ ...SESSION, password_change_required: false });
    expect(passwordChangeRequired()).toBe(false);
    saveSession({ ...SESSION, password_change_required: true });
    expect(passwordChangeRequired()).toBe(true);
    completePasswordChange({ ...SESSION.user, name: 'Ana María' });
    expect(passwordChangeRequired()).toBe(false);
    expect(getSession()).toEqual({ ...SESSION, user: { ...SESSION.user, name: 'Ana María' } });
  });

  it('sin sesión, completar el cambio no inventa una', () => {
    completePasswordChange(SESSION.user);
    expect(getSession()).toBeNull();
  });
});
