/** Petición del dataset de riego (`GET /datasets/irrigation`) a partir del periodo elegido. */
const HOUR_MS = 3_600_000;

/** Baja una fecha ISO a la hora en punto UTC, sin milisegundos. */
const floorToHour = (iso) =>
  new Date(Math.floor(Date.parse(iso) / HOUR_MS) * HOUR_MS).toISOString().replace('.000Z', 'Z');

/**
 * Ruta del dataset de un nodo. La API arma una fila por hora en punto y rechaza las fechas
 * con minutos, así que el periodo se baja a la hora en punto. Si el rango no cabe (más de
 * 31 días), la API responde 400 con el motivo y la pantalla lo muestra.
 *
 * @param {string} nodeId
 * @param {{ from: string, to: string }} range Fechas ISO del periodo del histórico.
 * @returns {string}
 */
export function datasetPath(nodeId, range) {
  const query = new URLSearchParams({
    node_id: nodeId,
    from: floorToHour(range.from),
    to: floorToHour(range.to),
  });
  return `/datasets/irrigation?${query}`;
}
