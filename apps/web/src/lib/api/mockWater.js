/**
 * Bombas en el simulador (`GET /water/pumps`, `POST /water/pumps/{id}/levels` y `GET
 * /water/pumps/{id}/history`), con un pozo de ejemplo que riega todos los nodos. Los litros
 * salen de las órdenes simuladas, como en el core.
 */

const DAY_MS = 24 * 60 * 60 * 1000;
// Colombia, UTC−5 todo el año: el mismo «día de la finca» que usa el core.
const FARM_OFFSET_MS = -5 * 60 * 60 * 1000;
const dayOf = (iso) => new Date(Date.parse(iso) + FARM_OFFSET_MS).toISOString().slice(0, 10);

/**
 * @param {{ getState: () => object, fail: (status: number, detail: string) => never }} deps
 */
export function createWaterRoutes({ getState, fail }) {
  function pumps() {
    const state = getState();
    state.pumps ??= [
      {
        id: 'bomba-demo',
        farm_id: state.farms[0]?.id,
        name: 'Pozo de prueba',
        source_kind: 'well',
        source_capacity_l: 12000,
        max_flow_lpm: 40,
        node_ids: state.devices.map((device) => device.node_id),
        levels: [{ level_l: 9500, measured_at: new Date(Date.now() - 3 * DAY_MS).toISOString() }],
      },
    ];
    return state.pumps;
  }

  const findPump = (pumpId) =>
    pumps().find((pump) => pump.id === pumpId) ?? fail(404, `No existe la bomba ${pumpId}`);

  /** `(emitida, litros)` de las órdenes de los nodos de la bomba que ya tienen litros. */
  const rows = (pump) =>
    getState()
      .commands.filter((c) => pump.node_ids.includes(c.node_id) && c.water_volume_l > 0)
      .map((c) => [c.issued_at, c.water_volume_l]);

  function read(pump) {
    const sum = (from) =>
      rows(pump)
        .filter(([at]) => Date.parse(at) >= from)
        .reduce((total, [, liters]) => total + liters, 0);
    const last = pump.levels.at(-1);
    const used = last ? sum(Date.parse(last.measured_at)) : 0;
    const available = last ? Math.max(0, last.level_l - used) : 0;
    const today = Date.parse(`${dayOf(new Date().toISOString())}T05:00:00Z`);
    return {
      id: pump.id,
      farm_id: pump.farm_id,
      name: pump.name,
      source_kind: pump.source_kind,
      source_capacity_l: pump.source_capacity_l,
      max_flow_lpm: pump.max_flow_lpm,
      node_ids: pump.node_ids,
      level: last && {
        measured_l: last.level_l,
        measured_at: last.measured_at,
        used_since_l: used,
        available_l: available,
        available_pct: Math.min(100, (available / pump.source_capacity_l) * 100),
      },
      water_today_l: sum(today),
      water_total_l: sum(0),
    };
  }

  function recordLevel({ params: [pumpId], body }) {
    const pump = findPump(pumpId);
    if (!(body.level_l >= 0)) fail(422, 'level_l debe ser mayor o igual a 0');
    if (body.level_l > pump.source_capacity_l) fail(422, 'La medición pasa la capacidad');
    pump.levels.push({ level_l: body.level_l, measured_at: body.measured_at });
    return read(pump);
  }

  function history({ params: [pumpId], query }) {
    const pump = findPump(pumpId);
    const count = Number(query.get('days') ?? 7);
    const days = Array.from({ length: count }, (_, i) =>
      dayOf(new Date(Date.now() - (count - 1 - i) * DAY_MS).toISOString()),
    ).map((day) => ({
      day,
      water_l: rows(pump)
        .filter(([at]) => dayOf(at) === day)
        .reduce((total, [, liters]) => total + liters, 0),
    }));
    return {
      pump_id: pump.id,
      days,
      total_l: days.reduce((total, day) => total + day.water_l, 0),
    };
  }

  return [
    ['GET', /^\/water\/pumps$/, () => pumps().map(read)],
    ['POST', /^\/water\/pumps\/([\w-]+)\/levels$/, recordLevel],
    ['GET', /^\/water\/pumps\/([\w-]+)\/history$/, history],
  ];
}
