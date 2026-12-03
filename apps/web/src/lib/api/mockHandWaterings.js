/**
 * Riegos a mano en el simulador (`GET`, `POST /irrigation/hand-waterings` y `DELETE
 * /irrigation/hand-waterings/{id}`). Imita los rangos y códigos de la API; quién puede borrar
 * no se simula: todos los riegos simulados son del usuario de la maqueta.
 */

const HOUR_MS = 60 * 60 * 1000;
const MAX_MINUTES = 240;
const MAX_LITERS = 1000;
const NOTES_MAX_LENGTH = 200;

/**
 * @param {{
 *   getState: () => object,
 *   fail: (status: number, detail: string) => never,
 *   userName: string,
 * }} deps
 */
export function createHandWateringRoutes({ getState, fail, userName }) {
  function waterings() {
    const state = getState();
    state.handWaterings ??= [
      {
        id: 1,
        node_id: state.devices[0]?.node_id,
        watered_at: new Date(Date.now() - 20 * HOUR_MS).toISOString(),
        duration_min: 15,
        water_l: 40,
        notes: 'Con manguera al pie del árbol',
        created_by: userName,
        is_mine: true,
      },
    ];
    return state.handWaterings;
  }

  function list({ query }) {
    const nodeId = query.get('node_id');
    const limit = Number(query.get('limit') ?? 20);
    return waterings()
      .filter((item) => !nodeId || item.node_id === nodeId)
      .sort((a, b) => b.watered_at.localeCompare(a.watered_at))
      .slice(0, limit);
  }

  function create({ body }) {
    const state = getState();
    if (!state.devices.some((device) => device.node_id === body.node_id)) {
      fail(404, 'Nodo no existe');
    }
    if (!body.watered_at || new Date(body.watered_at) > new Date()) {
      fail(422, 'La fecha del riego no puede ser futura');
    }
    const minutes = body.duration_min;
    if (minutes != null && (!Number.isInteger(minutes) || minutes < 1 || minutes > MAX_MINUTES)) {
      fail(422, `Los minutos van de 1 a ${MAX_MINUTES}`);
    }
    if (body.water_l != null && (body.water_l <= 0 || body.water_l > MAX_LITERS)) {
      fail(422, `Los litros van de más de 0 a ${MAX_LITERS}`);
    }
    if ((body.notes ?? '').length > NOTES_MAX_LENGTH) fail(422, 'Las notas son muy largas');
    const watering = {
      id: Math.max(0, ...waterings().map((item) => item.id)) + 1,
      node_id: body.node_id,
      watered_at: body.watered_at,
      duration_min: minutes ?? null,
      water_l: body.water_l ?? null,
      notes: body.notes || null,
      created_by: userName,
      is_mine: true,
    };
    waterings().push(watering);
    return watering;
  }

  function remove({ params: [wateringId] }) {
    const state = getState();
    const before = waterings().length;
    state.handWaterings = waterings().filter((item) => item.id !== Number(wateringId));
    if (state.handWaterings.length === before) fail(404, `No existe el riego a mano ${wateringId}`);
    return null;
  }

  return [
    ['GET', /^\/irrigation\/hand-waterings$/, list],
    ['POST', /^\/irrigation\/hand-waterings$/, create],
    ['DELETE', /^\/irrigation\/hand-waterings\/(\d+)$/, remove],
  ];
}
