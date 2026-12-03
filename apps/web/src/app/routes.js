/**
 * Rutas de las pantallas con nombre propio. Dicen lo mismo que el menú y nunca llevan un
 * identificador: el nodo o el reporte que se abre viaja en el estado de la navegación, que el
 * navegador conserva al recargar la pestaña, y no en la dirección.
 */

export const SURVEY_PATH = '/sistema/levantamiento';
export const NODES_PATH = '/nodos';
export const PH_PATH = '/nodos/ph';
export const NODE_DETAIL_PATH = '/nodos/ficha';
export const REPORTS_PATH = '/reportes';
export const REPORT_DETAIL_PATH = '/reportes/detalle';
export const WEATHER_SERVICE_PATH = '/sistema/servicio-climatico';
export const CONNECT_NODE_PATH = '/sistema/conectar-nodo';
export const FARMS_PATH = '/sistema/fincas';
export const USERS_PATH = '/sistema/usuarios';

/** Props de `Link` para abrir «Fincas y nodos» con el alta de una finca ya abierta. */
export const newFarmLink = { to: FARMS_PATH, state: { createFarm: true } };

/**
 * Props de `Link` (o argumentos de `navigate`) para abrir la ficha de un nodo.
 *
 * @param {string} nodeId `node_id` público del nodo.
 * @returns {{ to: string, state: { nodeId: string } }}
 */
export const nodeDetailLink = (nodeId) => ({ to: NODE_DETAIL_PATH, state: { nodeId } });

/**
 * Props de `Link` (o argumentos de `navigate`) para abrir el detalle de un reporte.
 *
 * @param {string} reportId
 * @returns {{ to: string, state: { reportId: string } }}
 */
export const reportDetailLink = (reportId) => ({ to: REPORT_DETAIL_PATH, state: { reportId } });

/**
 * Props de `Link` para abrir «Conectar nodo» con ese nodo elegido. Lleva la finca porque el
 * `node_id` solo es único dentro de su finca.
 *
 * @param {string} farmId
 * @param {string} nodeId
 * @returns {{ to: string, state: { farmId: string, nodeId: string } }}
 */
export const connectNodeLink = (farmId, nodeId) => ({
  to: CONNECT_NODE_PATH,
  state: { farmId, nodeId },
});
