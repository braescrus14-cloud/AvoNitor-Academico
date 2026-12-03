import { afterEach, describe, expect, it, vi } from 'vitest';

import { fetchModelInfo } from './useModelInfo';

function respond(status, body) {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue({
      ok: status < 400,
      status,
      json: async () => body,
      text: async () => JSON.stringify(body),
    }),
  );
}

describe('fetchModelInfo', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('sin modelo vigente (404) devuelve null en vez de fallar', async () => {
    respond(404, { detail: 'No hay un modelo de riego vigente' });
    await expect(fetchModelInfo()).resolves.toBeNull();
  });

  it('devuelve la ficha cuando hay modelo', async () => {
    respond(200, { model_version: 'irrigation-0.2.0' });
    await expect(fetchModelInfo()).resolves.toEqual({ model_version: 'irrigation-0.2.0' });
  });

  it('otros errores siguen siendo errores', async () => {
    respond(500, { detail: 'falló la base' });
    await expect(fetchModelInfo()).rejects.toMatchObject({ status: 500 });
  });
});
