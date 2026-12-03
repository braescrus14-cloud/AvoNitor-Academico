import { afterEach, describe, expect, it, vi } from 'vitest';

import { clearSession, getSession, saveSession } from '@/lib/auth/session';

import { ApiError, NO_CONNECTION_REASON, apiDownload, apiFetch, errorReason } from './client';

describe('apiFetch', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    clearSession();
  });

  it('antepone /api/v1 y devuelve el JSON', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, status: 200, json: async () => ({ status: 'ok' }) });
    vi.stubGlobal('fetch', fetchMock);

    await expect(apiFetch('/health')).resolves.toEqual({ status: 'ok' });
    expect(fetchMock.mock.calls[0][0]).toMatch(/\/api\/v1\/health$/);
  });

  it('lanza un error si la API responde con fallo', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 500, text: async () => 'boom' }),
    );
    await expect(apiFetch('/health')).rejects.toThrow('API 500');
  });

  it('envía el token de la sesión en Authorization', async () => {
    saveSession({ access_token: 'abc', user: { id: 1, name: 'Ana', email: 'a@b.co' } });
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 204 });
    vi.stubGlobal('fetch', fetchMock);

    await apiFetch('/devices');
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe('Bearer abc');
  });

  it('expone el código HTTP y el detail de la API en el error', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 409,
        text: async () => JSON.stringify({ detail: 'El nodo está desconectado' }),
      }),
    );
    await expect(apiFetch('/irrigation/nodes/nodo-02/commands')).rejects.toMatchObject({
      status: 409,
      message: 'API 409: El nodo está desconectado',
      detail: 'El nodo está desconectado',
    });
  });
  it('cierra la sesión si la API rechaza el token (vencido o revocado)', async () => {
    saveSession({ access_token: 'vencido', user: { id: 1, name: 'Ana', email: 'a@b.co' } });
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 401, text: async () => '' }),
    );
    await expect(apiFetch('/devices')).rejects.toMatchObject({ status: 401 });
    expect(getSession()).toBeNull();
  });

  it('no toca la sesión por otros errores, como un 403', async () => {
    saveSession({ access_token: 'abc', user: { id: 1, name: 'Ana', email: 'a@b.co' } });
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({ ok: false, status: 403, text: async () => '' }),
    );
    await expect(apiFetch('/users')).rejects.toMatchObject({ status: 403 });
    expect(getSession()).not.toBeNull();
  });
});

describe('apiDownload', () => {
  // jsdom no crea URLs de objetos: se simulan sin tocar el resto de `URL`.
  const fakeObjectUrls = Object.assign(class extends URL {}, {
    createObjectURL: () => 'blob:csv',
    revokeObjectURL: vi.fn(),
  });
  const csvResponse = (disposition) => ({
    ok: true,
    status: 200,
    headers: new Headers(disposition ? { 'Content-Disposition': disposition } : {}),
    blob: async () => new Blob(['a,b\n1,2\n'], { type: 'text/csv' }),
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    clearSession();
  });

  it('pide el archivo con el token y lo guarda con el nombre que da la API', async () => {
    saveSession({ access_token: 'abc', user: { id: 1, name: 'Ana', email: 'a@b.co' } });
    const fetchMock = vi
      .fn()
      .mockResolvedValue(csvResponse('attachment; filename="avonitor-reporte.csv"'));
    vi.stubGlobal('fetch', fetchMock);
    vi.stubGlobal('URL', fakeObjectUrls);
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    await expect(apiDownload('/reports/r1/csv', 'otro.csv')).resolves.toBe('avonitor-reporte.csv');
    expect(fetchMock.mock.calls[0][0]).toMatch(/\/api\/v1\/reports\/r1\/csv$/);
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe('Bearer abc');
    expect(click).toHaveBeenCalledTimes(1);
    expect(click.mock.contexts[0].download).toBe('avonitor-reporte.csv');
  });

  it('usa el nombre de respaldo si el navegador oculta Content-Disposition', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(csvResponse(null)));
    vi.stubGlobal('URL', fakeObjectUrls);
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});

    await expect(apiDownload('/reports/r1/csv', 'respaldo.csv')).resolves.toBe('respaldo.csv');
  });

  it('con un error de la API no guarda nada y lanza el motivo', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 409,
        text: async () => JSON.stringify({ detail: 'El reporte todavía se está generando' }),
      }),
    );
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click');

    const error = await apiDownload('/reports/r1/csv', 'x.csv').catch((caught) => caught);
    expect(errorReason(error)).toBe('El reporte todavía se está generando');
    expect(click).not.toHaveBeenCalled();
  });
});

describe('errorReason', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('muestra el motivo de la API sin el código delante', () => {
    expect(errorReason(new ApiError(409, 'Ese correo ya existe'))).toBe('Ese correo ya existe');
  });

  it('junta los mensajes de un 422 de FastAPI en vez de mostrar [object Object]', async () => {
    const detail = [
      { loc: ['body', 'email'], msg: 'value is not a valid email address' },
      { loc: ['body', 'password'], msg: 'String should have at least 8 characters' },
    ];
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        text: async () => JSON.stringify({ detail }),
      }),
    );
    const error = await apiFetch('/users').catch((caught) => caught);
    expect(errorReason(error)).toBe(
      'value is not a valid email address. String should have at least 8 characters',
    );
  });

  it('si la llamada no llegó a la API avisa que no hay conexión', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    const error = await apiFetch('/devices').catch((caught) => caught);
    expect(errorReason(error)).toBe(NO_CONNECTION_REASON);
  });

  it('con una respuesta vacía dice al menos el código', () => {
    expect(errorReason(new ApiError(502, ''))).toBe('La API respondió 502.');
  });
});
