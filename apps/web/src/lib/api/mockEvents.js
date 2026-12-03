/**
 * Alertas que el simulador genera mientras corre (reconexión de un nodo, riego automático,
 * suelo seco), con la forma de `GET /alerts`. En el sistema real las crea el core.
 */

/**
 * @param {object} state Estado del simulador.
 * @param {{ nodeId: string, severity: 'info' | 'warning' | 'critical', title: string, description: string }} alert
 * @param {Date} now
 * @returns {object} La alerta creada, en estado `new`.
 */
export function addAlert(state, { nodeId, severity, title, description }, now) {
  const at = now.toISOString();
  const alert = {
    id: Math.max(0, ...state.alerts.map((item) => item.id)) + 1,
    node_id: nodeId,
    severity,
    title,
    description,
    status: 'new',
    created_at: at,
    updated_at: at,
  };
  state.alerts.push(alert);
  return alert;
}

/** Nombre del nodo para los textos de las alertas. */
export function nodeName(state, nodeId) {
  return state.devices.find((device) => device.node_id === nodeId)?.name ?? nodeId;
}
