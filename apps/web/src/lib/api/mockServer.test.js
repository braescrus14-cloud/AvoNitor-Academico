import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { LIST_LIMIT_MAX } from './limits';
import { mockFetch, resetMockState } from './mockServer';

const NOW = new Date('2026-10-07T14:30:00Z');

/** Llama al simulador sin retardo y con el cuerpo serializado como lo hace la web. */
const call = (path, method = 'GET', body) =>
  mockFetch(path, { method, body: body && JSON.stringify(body) }, { latencyMs: 0 });

describe('mockServer', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(NOW);
    resetMockState(NOW);
  });

  afterEach(() => vi.useRealTimers());

  it('rechaza encender el riego sin duración, como el contrato irrigation-command.v1', async () => {
    await expect(
      call('/irrigation/nodes/nodo-01/commands', 'POST', { action: 'start' }),
    ).rejects.toMatchObject({ status: 422 });
  });

  it('rechaza una duración mayor al máximo permitido', async () => {
    const tooLong = { action: 'start', duration_s: 3601 };
    await expect(call('/irrigation/nodes/nodo-01/commands', 'POST', tooLong)).rejects.toMatchObject(
      { status: 422 },
    );
  });

  it('no envía órdenes a un nodo desconectado', async () => {
    const order = { action: 'start', duration_s: 60 };
    await expect(call('/irrigation/nodes/nodo-02/commands', 'POST', order)).rejects.toMatchObject({
      status: 409,
    });
  });

  it('cierra la válvula sola al cumplir duration_s', async () => {
    await call('/irrigation/nodes/nodo-01/commands', 'POST', { action: 'start', duration_s: 300 });
    expect((await call('/irrigation/nodes/nodo-01')).valve_open).toBe(true);

    vi.setSystemTime(new Date(NOW.getTime() + 300 * 1000));
    const status = await call('/irrigation/nodes/nodo-01');

    expect(status.valve_open).toBe(false);
    expect(status.active_command).toBeNull();
    const [lastCommand] = await call('/irrigation/commands?node_id=nodo-01');
    expect(lastCommand.status).toBe('completed');
  });

  it('ordena las alertas: nuevas primero y luego la más grave', async () => {
    const alerts = await call('/alerts');
    expect(alerts.map((alert) => alert.status)).toEqual(['new', 'new', 'seen', 'resolved']);
    expect(alerts.slice(0, 2).map((alert) => alert.severity)).toEqual(['critical', 'warning']);
  });

  it('guarda la respuesta a «¿Fue correcta?» solo en las alertas del modelo', async () => {
    const answered = await call('/alerts/89/feedback', 'POST', { correct: false });
    expect(answered).toMatchObject({ kind: 'anomaly', feedback: false });
    expect(answered.feedback_at).toBeTruthy();
    await expect(call('/alerts/88/feedback', 'POST', { correct: true })).rejects.toMatchObject({
      status: 409,
    });
  });

  it('no permite reabrir una alerta resuelta', async () => {
    await expect(call('/alerts/85', 'PATCH', { status: 'seen' })).rejects.toMatchObject({
      status: 409,
    });
  });

  it('ajusta una regla de alerta y rechaza un umbral fuera del rango de la variable', async () => {
    const [rule] = await call('/alerts/rules');
    const changed = await call(`/alerts/rules/${rule.id}`, 'PATCH', { threshold_value: 38 });
    expect(changed.threshold_value).toBe(38);
    await expect(
      call(`/alerts/rules/${rule.id}`, 'PATCH', { threshold_value: 120 }),
    ).rejects.toMatchObject({ status: 400 });
    await expect(call(`/alerts/rules/${rule.id}`, 'PATCH', {})).rejects.toMatchObject({
      status: 422,
    });
  });

  it('rechaza un pH fuera de 0–14', async () => {
    const reading = { node_id: 'nodo-01', value: 15, measured_at: NOW.toISOString() };
    await expect(call('/telemetry/manual-readings', 'POST', reading)).rejects.toMatchObject({
      status: 422,
    });
  });

  it('anota, lista y borra un riego a mano, y rechaza uno futuro', async () => {
    const watering = { node_id: 'nodo-01', watered_at: NOW.toISOString(), duration_min: 10 };
    const created = await call('/irrigation/hand-waterings', 'POST', watering);
    const listed = await call('/irrigation/hand-waterings?node_id=nodo-01');
    expect(listed[0]).toMatchObject({ id: created.id, duration_min: 10, water_l: null });
    await call(`/irrigation/hand-waterings/${created.id}`, 'DELETE');
    const after = await call('/irrigation/hand-waterings?node_id=nodo-01');
    expect(after.map((item) => item.id)).not.toContain(created.id);
    const future = { ...watering, watered_at: new Date(Date.now() + 3600 * 1000).toISOString() };
    await expect(call('/irrigation/hand-waterings', 'POST', future)).rejects.toMatchObject({
      status: 422,
    });
  });

  it('da puntos de 5 min hasta 6 h, como la API', async () => {
    const from = new Date(NOW.getTime() - 6 * 3600 * 1000).toISOString();
    const query = `node_id=nodo-01&variable=soil_moisture_pct&from=${from}&to=${NOW.toISOString()}`;
    const history = await call(`/telemetry/history?${query}`);
    expect(history.interval).toBe('5m');
    const [first, second] = history.points.map((point) => Date.parse(point.ts));
    expect(second - first).toBe(5 * 60 * 1000);
  });

  it('agrupa por día los rangos de más de 7 días', async () => {
    const from = new Date(NOW.getTime() - 30 * 24 * 3600 * 1000).toISOString();
    const query = `node_id=nodo-01&variable=soil_moisture_pct&from=${from}&to=${NOW.toISOString()}`;
    const history = await call(`/telemetry/history?${query}`);
    expect(history.interval).toBe('1d');
    expect(history.unit).toBe('%');
  });

  describe('luz de telemetry.v2', () => {
    const isFraction = (value) => typeof value === 'number' && value >= 0 && value <= 1;

    it('da la luz en vivo como booleano y no manda lux', async () => {
      const [device] = await call('/devices');
      const { readings } = await call('/telemetry/recent?node_id=nodo-01&limit=20');
      expect(typeof device.latest_reading.light_detected).toBe('boolean');
      expect(readings.every((reading) => typeof reading.light_detected === 'boolean')).toBe(true);
      expect(JSON.stringify([device, readings])).not.toContain('illuminance_lux');
    });

    it('agrega la luz como fracción de lecturas con luz, con mínimo y máximo de 0 o 1', async () => {
      const from = new Date(NOW.getTime() - 24 * 3600 * 1000).toISOString();
      const query = `node_id=nodo-01&variable=light_detected&from=${from}&to=${NOW.toISOString()}`;
      const history = await call(`/telemetry/history?${query}`);
      expect(history.unit).toBe('fracción');
      expect(history.points.every((point) => isFraction(point.avg))).toBe(true);
      expect(history.points.every((point) => [0, 1].includes(point.min))).toBe(true);
      expect(history.points.every((point) => [0, 1].includes(point.max))).toBe(true);
      expect(isFraction(history.summary.avg)).toBe(true);
    });

    it('resume la luz como fracción en los reportes y en las entradas del modelo', async () => {
      const report = await call('/reports/r-0012');
      const runs = await call('/analysis/runs?node_id=nodo-01');
      for (const node of report.summary.nodes) {
        expect(isFraction(node.variables.light_detected.avg)).toBe(true);
      }
      expect(runs.every((run) => isFraction(run.inputs.light_detected))).toBe(true);
    });
  });

  it('entra con el rol del usuario simulado para probar los dos tipos de usuario', async () => {
    const admin = await call('/auth/login', 'POST', {
      email: 'admin@avonitor.example',
      password: 'x',
    });
    const other = await call('/auth/login', 'POST', { email: 'otra@finca.co', password: 'x' });
    expect(admin.user.role).toBe('admin');
    expect(other.user.role).toBe('farmer');
  });

  it('registra el agua aplicada al terminar un riego', async () => {
    const before = await call('/irrigation/nodes/nodo-01');
    await call('/irrigation/nodes/nodo-01/commands', 'POST', { action: 'start', duration_s: 120 });
    vi.setSystemTime(new Date(NOW.getTime() + 120 * 1000));
    const status = await call('/irrigation/nodes/nodo-01');
    const [lastCommand] = await call('/irrigation/commands?node_id=nodo-01');
    expect(lastCommand.water_volume_l).toBeGreaterThan(0);
    expect(status.water_today_l).toBeCloseTo(before.water_today_l + lastCommand.water_volume_l);
  });

  it('un análisis nuevo actualiza la última recomendación de los nodos en línea', async () => {
    const [run] = await call('/analysis/runs', 'POST');
    const latest = await call('/irrigation/recommendations/latest');
    expect(latest.find((item) => item.node_id === run.node_id).id).toBe(run.id);
  });

  it('no permite eliminar al único administrador del sistema', async () => {
    await expect(call('/users/2', 'DELETE')).rejects.toMatchObject({ status: 409 });
  });

  it('no crea dos usuarios con el mismo correo aunque cambien las mayúsculas', async () => {
    const [existing] = await call('/users');
    await expect(
      call('/users', 'POST', {
        name: 'Otra',
        email: existing.email.toUpperCase(),
        role: 'farmer',
        password: 'temporal-123',
        farm_ids: ['finca-uts'],
      }),
    ).rejects.toMatchObject({ status: 409 });
  });

  it('crea usuarios solo con una contraseña temporal de 8 caracteres o más', async () => {
    const user = {
      name: 'Nueva',
      email: 'nueva@example.test',
      role: 'farmer',
      farm_ids: ['finca-uts'],
    };
    await expect(call('/users', 'POST', user)).rejects.toMatchObject({ status: 422 });
    await expect(call('/users', 'POST', { ...user, password: 'corta' })).rejects.toMatchObject({
      status: 422,
    });
    const created = await call('/users', 'POST', { ...user, password: 'temporal-123' });
    expect(created.password).toBeUndefined();
    expect(created.status).toBe('invited');
    expect(created.farm_ids).toEqual(['finca-uts']);
  });

  it('cambia las fincas de un agricultor y rechaza vaciarlas o dárselas a un admin', async () => {
    const users = await call('/users');
    const farmer = users.find((user) => user.role === 'farmer');
    const admin = users.find((user) => user.role === 'admin');
    const put = (user, farmIds) => call(`/users/${user.id}/farms`, 'PUT', { farm_ids: farmIds });
    await expect(put(farmer, [])).rejects.toMatchObject({ status: 422 });
    await expect(put(farmer, ['no-existe'])).rejects.toMatchObject({ status: 400 });
    await expect(put(admin, ['finca-uts'])).rejects.toMatchObject({ status: 409 });
    expect((await put(farmer, ['finca-uts', 'finca-uts'])).farm_ids).toEqual(['finca-uts']);
  });

  it('pide fincas a un agricultor, ninguna a un admin, y que existan', async () => {
    const user = { name: 'Otra', email: 'otra@example.test', password: 'temporal-123' };
    const cases = [
      [{ role: 'farmer', farm_ids: [] }, 422],
      [{ role: 'admin', farm_ids: ['finca-uts'] }, 422],
      [{ role: 'farmer', farm_ids: ['no-existe'] }, 400],
    ];
    for (const [fields, status] of cases) {
      await expect(call('/users', 'POST', { ...user, ...fields })).rejects.toMatchObject({
        status,
      });
    }
    expect((await call('/users')).map((item) => item.email)).not.toContain(user.email);
  });

  it('rechaza reportes de más de 90 días', async () => {
    const report = {
      from: new Date(NOW.getTime() - 91 * 24 * 3600 * 1000).toISOString(),
      to: NOW.toISOString(),
      node_ids: ['nodo-01'],
    };
    await expect(call('/reports', 'POST', report)).rejects.toMatchObject({ status: 422 });
  });

  describe('en vivo', () => {
    const later = (seconds) => vi.setSystemTime(new Date(NOW.getTime() + seconds * 1000));
    const recent = (query) => call(`/telemetry/recent?node_id=nodo-01&${query}`);

    it('publica lecturas nuevas con seq creciente mientras pasa el tiempo', async () => {
      const before = await recent('limit=1');
      later(60);
      const { readings } = await recent(`after=${before.readings[0].ts}`);

      expect(readings.length).toBeGreaterThan(0);
      const seqs = [before.readings[0].seq, ...readings.map((reading) => reading.seq)];
      expect(seqs).toEqual([...seqs].sort((a, b) => a - b));
      expect((await call('/devices'))[0].latest_reading.ts).toBe(readings.at(-1).ts);
    });

    it('con `after` devuelve solo lo nuevo, para no volver a bajar toda la ventana', async () => {
      const { readings } = await recent('limit=5');
      const again = await recent(`after=${readings.at(-1).ts}`);
      expect(again.readings).toEqual([]);
    });

    it('rechaza pedir más lecturas de las permitidas', async () => {
      await expect(recent('limit=721')).rejects.toMatchObject({ status: 422 });
    });

    it('rechaza historiales de más de 100, como la API', async () => {
      // La línea de tiempo pedía 400 y la API real respondía 422 sin que ninguna prueba lo viera.
      for (const path of ['/irrigation/commands', '/analysis/runs']) {
        await expect(call(`${path}?limit=${LIST_LIMIT_MAX + 1}`)).rejects.toMatchObject({
          status: 422,
        });
        await expect(call(`${path}?limit=${LIST_LIMIT_MAX}`)).resolves.toBeInstanceOf(Array);
      }
    });

    it('el riego sube la humedad del suelo', async () => {
      const soilNow = (await call('/devices'))[0].latest_reading.soil_moisture_pct;
      await call('/irrigation/nodes/nodo-01/commands', 'POST', {
        action: 'start',
        duration_s: 300,
      });
      later(300);
      const soilAfter = (await call('/devices'))[0].latest_reading.soil_moisture_pct;
      expect(soilAfter).toBeGreaterThan(soilNow + 3);
    });

    it('informa los litros que lleva el riego en curso', async () => {
      await call('/irrigation/nodes/nodo-01/commands', 'POST', {
        action: 'start',
        duration_s: 300,
      });
      later(60);
      const status = await call('/irrigation/nodes/nodo-01');
      expect(status.active_command.water_volume_l).toBeGreaterThan(0);
    });

    it('no abre otra vez una válvula que ya está regando', async () => {
      const order = { action: 'start', duration_s: 60 };
      await call('/irrigation/nodes/nodo-01/commands', 'POST', order);
      await expect(call('/irrigation/nodes/nodo-01/commands', 'POST', order)).rejects.toMatchObject(
        { status: 409 },
      );
    });

    it('sin mensajes perdidos, la pérdida de datos es 0 % y llegan todas las lecturas', async () => {
      vi.spyOn(Math, 'random').mockReturnValue(0.5);
      resetMockState(NOW);
      const [node] = await call('/system/sensors');
      expect(node.readings_last_hour).toBe(node.expected_readings_per_hour);
      expect(node.packet_loss_pct).toBe(0);
      vi.restoreAllMocks();
    });

    it('el nodo desconectado vuelve y lo avisa con una alerta nueva', async () => {
      later(120);
      const devices = await call('/devices');
      const alerts = await call('/alerts?status=new');
      expect(devices.find((device) => device.node_id === 'nodo-02').online).toBe(true);
      expect(alerts.some((alert) => alert.title === 'Nodo 02 volvió a conectarse')).toBe(true);
    });

    it('ejecuta el modelo cuando llega la hora programada y riega en modo automático', async () => {
      const { next_run_at: nextRunAt } = await call('/analysis/model');
      vi.setSystemTime(new Date(nextRunAt));
      const [run] = await call('/analysis/runs?node_id=nodo-01&limit=1');
      const status = await call('/irrigation/nodes/nodo-01');

      expect(run.created_at).toBe(nextRunAt);
      expect(run.trigger).toBe('automatic');
      expect(status.valve_open).toBe(run.irrigation_recommended);
      expect(status.active_command?.origin ?? 'automatic').toBe('automatic');
    });
  });

  it('arranca con el agua de los riegos que ya se hicieron hoy', async () => {
    const midnight = new Date(NOW);
    midnight.setHours(0, 0, 0, 0);
    const commands = await call('/irrigation/commands?node_id=nodo-01&limit=100');
    const today = commands
      .filter((item) => item.status === 'completed' && Date.parse(item.issued_at) >= midnight)
      .reduce((total, item) => total + item.water_volume_l, 0);
    const status = await call('/irrigation/nodes/nodo-01');
    expect(today).toBeGreaterThan(0);
    expect(status.water_today_l).toBeCloseTo(today);
  });

  describe('histórico que reproduce la consola', () => {
    const history = (nodeId, fromMs) => {
      const from = new Date(NOW.getTime() - fromMs).toISOString();
      const query = `node_id=${nodeId}&variable=soil_moisture_pct&from=${from}&to=${NOW.toISOString()}`;
      return call(`/telemetry/history?${query}`);
    };

    it('no tiene puntos después de la última conexión de un nodo desconectado', async () => {
      const devices = await call('/devices');
      const offline = devices.find((device) => !device.online);
      const { points } = await history(offline.node_id, 24 * 3600 * 1000);
      expect(points.length).toBeGreaterThan(0);
      expect(points.every((point) => point.ts <= offline.last_seen_at)).toBe(true);
    });

    it('sube la humedad del suelo después de cada riego', async () => {
      const commands = await call('/irrigation/commands?node_id=nodo-01&limit=100');
      const irrigation = commands.find(
        (item) =>
          item.status === 'completed' &&
          item.action === 'start' &&
          NOW - Date.parse(item.issued_at) < 3 * 24 * 3600 * 1000,
      );
      const startMs = Date.parse(irrigation.issued_at);
      const endMs = startMs + irrigation.duration_s * 1000;
      const { points } = await history('nodo-01', 4 * 24 * 3600 * 1000);
      const before = points.filter((point) => Date.parse(point.ts) <= startMs).at(-1);
      const after = points.find((point) => Date.parse(point.ts) >= endMs);
      expect(after.avg).toBeGreaterThan(before.avg);
    });
  });
  it('el nodo simulado se conecta unos segundos después de preparar su código', async () => {
    const { farm_id: farmId } = (await call('/devices'))[0];
    const prepared = await call(`/devices/nodo-01/connection-code?farm_id=${farmId}`, 'POST');
    expect(prepared.code.startsWith('AVN1.')).toBe(true);
    const check = (at) => {
      vi.setSystemTime(new Date(NOW.getTime() + at * 1000));
      const since = encodeURIComponent(prepared.prepared_at);
      return call(`/devices/nodo-01/connection-check?farm_id=${farmId}&since=${since}`);
    };
    expect((await check(1)).status).toBe('waiting');
    expect((await check(60)).status).toBe('ok');
    await expect(
      call(`/devices/nodo-09/connection-code?farm_id=${farmId}`, 'POST'),
    ).rejects.toMatchObject({ status: 404 });
  });
});
