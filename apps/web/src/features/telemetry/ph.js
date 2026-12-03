/**
 * Resumen de los registros de pH por nodo: el último, el anterior (para mostrar cuánto
 * cambió) y cuántos hay. Los registros llegan de `GET /telemetry/manual-readings`, del más
 * reciente al más viejo.
 *
 * @param {{ node_id: string, value: number, measured_at: string }[]} readings
 * @returns {Record<string, { latest: object, previous: object | null, count: number }>}
 */
export function phByNode(readings = []) {
  const byNode = {};
  for (const reading of readings) {
    const entry = byNode[reading.node_id];
    if (!entry) {
      byNode[reading.node_id] = { latest: reading, previous: null, count: 1 };
    } else {
      if (!entry.previous) entry.previous = reading;
      entry.count += 1;
    }
  }
  return byNode;
}
