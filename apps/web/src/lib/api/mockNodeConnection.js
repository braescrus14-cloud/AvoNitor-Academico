/**
 * Conectar un nodo en el simulador (ADR 0014): `POST /devices/{id}/connection-code` y
 * `GET /devices/{id}/connection-check`. El nodo «se conecta» solo unos segundos después de
 * preparar el código, para ver la prueba en vivo avanzar sin una placa.
 */

// Segundos después de preparar el código en que el nodo simulado se conecta y manda su lectura.
const CONNECTS_AFTER_S = 8;
const FIRST_READING_AFTER_S = 16;
const SIMULATED_RSSI_DBM = -63;

const step = (key, label, status, detail) => ({ key, label, status, detail });

/**
 * @param {{ getState: () => object, fail: (status: number, detail: string) => never }} deps
 */
export function createNodeConnectionRoutes({ getState, fail }) {
  const findNode = (nodeId, farmId) =>
    getState().devices.find((device) => device.node_id === nodeId && device.farm_id === farmId) ??
    fail(404, `Nodo desconocido ${farmId}/${nodeId}`);

  function prepareCode({ params: [nodeId], query }) {
    const node = findNode(nodeId, query.get('farm_id'));
    const password = `simulada-${Math.random().toString(36).slice(2, 14)}`;
    return {
      node_id: node.node_id,
      farm_id: node.farm_id,
      username: node.node_id,
      password,
      broker_host: 'broker.simulado.invalid',
      broker_port: 8883,
      tls: true,
      code: `AVN1.${btoa(`broker.simulado.invalid\n8883\n${node.node_id}\n${password}`)}`,
      prepared_at: new Date().toISOString(),
    };
  }

  function checkConnection({ params: [nodeId], query }) {
    findNode(nodeId, query.get('farm_id'));
    const since = query.get('since');
    const elapsedS = since ? (Date.now() - Date.parse(since)) / 1000 : Infinity;
    const online = elapsedS >= CONNECTS_AFTER_S;
    const reading = elapsedS >= FIRST_READING_AFTER_S;
    const steps = [
      online
        ? step(
            'server',
            'Conexión con el servidor',
            'ok',
            'El nodo está conectado al servidor de AvoNitor.',
          )
        : step('server', 'Conexión con el servidor', 'waiting', 'Esperando al nodo.'),
      reading
        ? step('reading', 'Primera lectura', 'ok', 'Llegó una lectura del nodo.')
        : step('reading', 'Primera lectura', 'waiting', 'El nodo mide cada minuto.'),
      reading
        ? step('sensors', 'Sensores', 'ok', 'Suelo, aire y luz responden.')
        : step('sensors', 'Sensores', 'waiting', 'Se revisan con la lectura.'),
      reading
        ? step('signal', 'Señal Wi-Fi', 'ok', `Buena (${SIMULATED_RSSI_DBM} dBm).`)
        : step('signal', 'Señal Wi-Fi', 'waiting', 'Se mide con la lectura.'),
    ];
    return {
      node_id: nodeId,
      status: reading ? 'ok' : 'waiting',
      steps,
      last_seen_at: online ? new Date().toISOString() : null,
      rssi_dbm: reading ? SIMULATED_RSSI_DBM : null,
    };
  }

  return [
    ['POST', /^\/devices\/([\w-]+)\/connection-code$/, prepareCode],
    ['GET', /^\/devices\/([\w-]+)\/connection-check$/, checkConnection],
  ];
}
