/**
 * Alta de fincas, lotes y nodos en el simulador (`POST /farms`, `GET`/`POST
 * /farms/{farm_id}/plots` y `POST /devices`), con los mismos errores que la API.
 */

/** Identificador de los tópicos MQTT (`contracts/mqtt-topics.md`). */
const PUBLIC_ID = /^[a-z0-9]+(-[a-z0-9]+)*$/;

/**
 * Lotes del simulador: los de sus nodos, todos con Hass.
 *
 * @param {{ farm_id: string, lot: string }[]} devices
 * @returns {{ farm_id: string, name: string, area_ha: number | null, variety: string }[]}
 */
export function createPlotSeeds(devices) {
  const names = new Map(devices.map((device) => [`${device.farm_id}/${device.lot}`, device]));
  return [...names.values()].map((device) => ({
    farm_id: device.farm_id,
    name: device.lot,
    area_ha: null,
    variety: 'Hass',
  }));
}

/**
 * @param {{ getState: () => object, fail: (status: number, detail: string) => never }} deps
 */
export function createFarmSetupRoutes({ getState, fail }) {
  const findFarm = (farmId) =>
    getState().farms.find((farm) => farm.id === farmId) ??
    fail(404, `No existe la finca '${farmId}'`);

  function createFarm({ body }) {
    if (!PUBLIC_ID.test(body.id ?? '')) fail(422, 'Identificador: no tiene el formato esperado');
    const state = getState();
    if (state.farms.some((farm) => farm.id === body.id))
      fail(409, `Ya existe la finca '${body.id}'`);
    const farm = { ...body };
    state.farms.push(farm);
    return farm;
  }

  function listPlots({ params: [farmId] }) {
    findFarm(farmId);
    return getState()
      .plots.filter((plot) => plot.farm_id === farmId)
      .map(({ name, area_ha, variety }) => ({ name, area_ha, variety }));
  }

  function createPlot({ params: [farmId], body }) {
    findFarm(farmId);
    const state = getState();
    if (state.plots.some((plot) => plot.farm_id === farmId && plot.name === body.name)) {
      fail(409, `La finca '${farmId}' ya tiene el lote '${body.name}'`);
    }
    const plot = { area_ha: null, variety: null, ...body, farm_id: farmId };
    state.plots.push(plot);
    return { name: plot.name, area_ha: plot.area_ha, variety: plot.variety };
  }

  function createNode({ body }) {
    findFarm(body.farm_id);
    const state = getState();
    if (!state.plots.some((plot) => plot.farm_id === body.farm_id && plot.name === body.plot)) {
      fail(404, `La finca '${body.farm_id}' no tiene el lote '${body.plot}'`);
    }
    if (!PUBLIC_ID.test(body.node_id ?? '')) fail(422, 'Nodo: no tiene el formato esperado');
    if (state.devices.some((device) => device.node_id === body.node_id)) {
      fail(409, `La finca ya tiene el nodo '${body.node_id}'`);
    }
    // Recién registrado: sin estado ni lecturas hasta que el nodo se conecte. La simulación en
    // vivo lo trata como a los demás, así que necesita su propio estado de lecturas y de riego.
    const [first] = state.devices;
    const firstLive = state.live.nodes[first.node_id];
    state.live.nodes[body.node_id] = {
      ...firstLive,
      seq: 0,
      missing: [...firstLive.missing],
      readings: [],
    };
    state.irrigationSettings[body.node_id] = {
      ...state.irrigationSettings[first.node_id],
      automatic_mode: false,
      active_command: null,
      water_today_l: 0,
    };
    state.devices.push({
      node_id: body.node_id,
      farm_id: body.farm_id,
      name: body.name,
      lot: body.plot,
      latitude: body.latitude ?? null,
      longitude: body.longitude ?? null,
      online: false,
      last_seen_at: null,
      firmware_version: null,
      valve_open: null,
      rssi_dbm: null,
      latest_reading: null,
    });
    return { node_id: body.node_id, farm_id: body.farm_id, name: body.name, lot: body.plot };
  }

  return [
    ['POST', /^\/farms$/, createFarm],
    ['GET', /^\/farms\/([\w-]+)\/plots$/, listPlots],
    ['POST', /^\/farms\/([\w-]+)\/plots$/, createPlot],
    ['POST', /^\/devices$/, createNode],
  ];
}
