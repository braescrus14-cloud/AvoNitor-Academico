/**
 * Cifras de Sistema › Fincas y nodos a partir de `GET /farms` y `GET /devices`: solo cuenta
 * lo que devuelve la API.
 */

/**
 * Fincas registradas, nodos activos y cuántos están en línea, y nodos de cada finca.
 *
 * @param {{ id: string }[]} farms
 * @param {{ farm_id: string, online: boolean }[]} nodes
 */
export function farmsSummary(farms, nodes) {
  const byFarm = Object.fromEntries(farms.map((farm) => [farm.id, { nodes: 0, online: 0 }]));
  for (const node of nodes) {
    const counts = byFarm[node.farm_id];
    if (!counts) continue;
    counts.nodes += 1;
    if (node.online) counts.online += 1;
  }
  return {
    farms: farms.length,
    nodes: nodes.length,
    online: nodes.filter((node) => node.online).length,
    byFarm,
  };
}
