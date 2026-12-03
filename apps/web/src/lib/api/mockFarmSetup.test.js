import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { mockFetch, resetMockState } from './mockServer';

const NOW = new Date('2026-10-07T14:30:00Z');
const FARM = {
  id: 'finca-norte',
  name: 'Finca Norte',
  municipality: 'Lebrija, Santander',
  latitude: 7.11,
  longitude: -73.22,
};

const call = (path, method = 'GET', body) =>
  mockFetch(path, { method, body: body && JSON.stringify(body) }, { latencyMs: 0 });

describe('alta de fincas en el simulador', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(NOW);
    resetMockState(NOW);
  });

  afterEach(() => vi.useRealTimers());

  it('crea la finca una sola vez y la lista con las demás', async () => {
    await expect(call('/farms', 'POST', FARM)).resolves.toEqual(FARM);
    await expect(call('/farms', 'POST', FARM)).rejects.toMatchObject({ status: 409 });
    await expect(call('/farms', 'POST', { ...FARM, id: 'Finca 2' })).rejects.toMatchObject({
      status: 422,
    });
    expect((await call('/farms')).map((farm) => farm.id)).toEqual(['finca-uts', 'finca-norte']);
  });

  it('lista los lotes de la finca con su variedad, y 404 si la finca no existe', async () => {
    const plots = await call('/farms/finca-uts/plots');
    expect(plots.map((plot) => plot.name)).toEqual(['Lote norte', 'Lote sur']);
    expect(plots.every((plot) => plot.variety === 'Hass')).toBe(true);
    await expect(call('/farms/no-existe/plots')).rejects.toMatchObject({ status: 404 });
  });

  it('agrega un lote y registra un nodo en él, sin repetidos', async () => {
    const plot = { name: 'Lote alto', area_ha: 1.5, variety: null };
    await expect(call('/farms/finca-uts/plots', 'POST', plot)).resolves.toEqual(plot);
    await expect(call('/farms/finca-uts/plots', 'POST', plot)).rejects.toMatchObject({
      status: 409,
    });
    const node = { farm_id: 'finca-uts', plot: 'Lote alto', node_id: 'nodo-07', name: 'Nodo 07' };
    await expect(call('/devices', 'POST', node)).resolves.toEqual({
      node_id: 'nodo-07',
      farm_id: 'finca-uts',
      name: 'Nodo 07',
      lot: 'Lote alto',
    });
    await expect(call('/devices', 'POST', node)).rejects.toMatchObject({ status: 409 });
    await expect(call('/devices', 'POST', { ...node, plot: 'No existe' })).rejects.toMatchObject({
      status: 404,
    });
  });

  it('el nodo nuevo sigue sin lecturas hasta conectarse y no frena la simulación', async () => {
    const node = { farm_id: 'finca-uts', plot: 'Lote sur', node_id: 'nodo-07', name: 'Nodo 07' };
    await call('/devices', 'POST', node);
    vi.setSystemTime(new Date(NOW.getTime() + 10 * 60 * 1000));
    const created = (await call('/devices')).find((device) => device.node_id === 'nodo-07');
    expect(created).toMatchObject({ online: false, latest_reading: null, lot: 'Lote sur' });
    // El nodo caído de la semilla sí vuelve: la simulación siguió avanzando con el nodo nuevo.
    const seeded = (await call('/devices')).find((device) => device.node_id === 'nodo-02');
    expect(seeded.online).toBe(true);
  });

  it('GET /devices con farm_id trae solo los nodos de esa finca', async () => {
    await call('/farms', 'POST', FARM);
    await call('/farms/finca-norte/plots', 'POST', { name: 'Lote alto' });
    const node = { farm_id: 'finca-norte', plot: 'Lote alto', node_id: 'nodo-07', name: 'Nodo 07' };
    await call('/devices', 'POST', node);
    const ids = (farmId) =>
      call(`/devices?farm_id=${farmId}`).then((items) => items.map((item) => item.node_id));
    expect(await ids('finca-norte')).toEqual(['nodo-07']);
    expect(await ids('finca-uts')).toEqual(['nodo-01', 'nodo-02']);
  });
});
