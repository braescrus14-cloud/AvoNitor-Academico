/**
 * Cables y tubos de la maqueta: las sondas y la electroválvula al nodo, el DHT22 a su
 * prensaestopas, el tubo de goteo de la válvula a la estaca, el cable de red del router al
 * servidor y los cables de corriente a la regleta. Devuelve sus rutas: el dato viaja por
 * ellas.
 */
import { tube } from '../draw.mjs';
import { SOIL, SOIL_TOP } from '../scene.mjs';

const CABLE_R = 0.9;
const DRIP_R = 1.2;
const ON_BENCH = CABLE_R;
const BENCH = ['stand.plate'];
const reversed = (points) => [...points].reverse();
/** Altura de los cables de las sondas sobre el bloque: libran el marco y las cabezas. */
const OVER_SOIL = SOIL_TOP + 22;
/** Calle de la electroválvula sobre el banco: delante de la bandeja de tierra. */
const STREET_Y = SOIL.y + SOIL.d + 5;

/**
 * @param {{ node: object, soil: object, valve: object, server: object, phone: object }} at
 *   Puntos de cada parte (`NODE`, `SOIL_LIVE`, `VALVE_LIVE`, `SERVER_LIVE`, `PHONE_LIVE`).
 * @returns {Record<string, number[][]>} Ruta de cada cable, del primer extremo al segundo.
 */
export function cables({ node, soil, valve, server, phone }) {
  return { ...fieldCables({ node, soil, valve }), ...networkCables({ server, phone }) };
}

/**
 * Los cables del campo: sondas, electroválvula y DHT22 al nodo, y el tubo de goteo de la
 * válvula a la estaca. Los usa también la figura «Kit del nodo».
 *
 * @param {{ node: object, soil: object, valve: object }} at Puntos de cada parte.
 * @returns {Record<string, number[][]>} Ruta de cada cable.
 */
export function fieldCables({ node, soil, valve }) {
  const routes = {};
  const options = { tone: 'mid', limp: true, bend: 4 };
  // Cada cable sale de su prensaestopas hasta su carril, baja por delante de la caja y, ya
  // sobre el bloque, va a su sonda por encima de la tierra; el de la válvula sigue hasta el
  // banco y corre por la calle de adelante.
  const out = (gland) => [gland.end, [gland.end[0], gland.lane - 2, gland.end[2]], [gland.end[0], gland.lane, gland.end[2] - 3], [gland.end[0], gland.lane, OVER_SOIL]];
  soil.probes.forEach((top, i) => {
    const [x, y, z] = top;
    const gland = node.glands[`probe${i}`];
    // El último tramo antes de bajar a la sonda va hacia +x o +y: en pantalla esos dos bajan,
    // y un tramo que sube seguido de la bajada se dobla sobre sí mismo.
    const approach = y > gland.lane ? [[x, gland.lane, OVER_SOIL]] : [[x - 6, gland.lane, OVER_SOIL], [x - 6, y, OVER_SOIL]];
    routes[`probe${i}`] = reversed([...out(gland), ...approach, [x, y, OVER_SOIL], [x, y, z + 2], top]);
    tube(`cable.probe${i}`, routes[`probe${i}`], CABLE_R, options);
  });

  const lead = valve.lead;
  const valveGland = node.glands.valve;
  routes.valve = tube('cable.valve', [...out(valveGland).slice(0, -1), [valveGland.end[0], valveGland.lane, ON_BENCH], [valveGland.end[0], STREET_Y, ON_BENCH], [lead[0], STREET_Y, ON_BENCH], [lead[0], STREET_Y, lead[2] + 4], [lead[0], lead[1], lead[2] + 4], lead], CABLE_R, { ...options, touch: BENCH });

  routes.dht = tube('cable.dht', [node.dhtGland, [node.dhtGland[0], node.dhtGland[1], node.shield[2]]], CABLE_R, { tone: 'mid' });

  const drip = valve.drip;
  const inlet = soil.inlet;
  routes.drip = tube('drip.tube', [drip, [drip[0] - 6, drip[1], drip[2]], [drip[0] - 9, drip[1], inlet[2] + 6], [inlet[0], inlet[1], inlet[2] + 6], inlet], DRIP_R, { tone: 'hi', bend: 6 });
  return routes;
}

/**
 * El cable de red del router al servidor y los cables de corriente a la regleta.
 *
 * @param {{ server: object, phone: object }} at Puntos del servidor y del celular.
 * @returns {Record<string, number[][]>} Ruta del cable de red.
 */
function networkCables({ server, phone }) {
  const routes = {};
  const options = { tone: 'mid', limp: true, bend: 4 };

  const [routerEnd, serverEnd] = server.ethernet;
  const gap = (routerEnd[0] + serverEnd[0]) / 2;
  routes.ethernet = tube('cable.ethernet', [routerEnd, [routerEnd[0] + 2, routerEnd[1], routerEnd[2]], [gap, (routerEnd[1] + serverEnd[1]) / 2, ON_BENCH], [serverEnd[0] - 2, serverEnd[1], serverEnd[2]], serverEnd], CABLE_R, { ...options, bend: 3, touch: BENCH });

  // Los cables de corriente salen por arriba de cada enchufe y bajan a su aparato.
  const [routerPlug, serverPlug, phonePlug] = server.plugs;
  const rise = ([x, y, z], reach) => [[x, y, z + 7], [x, y + reach, z + 6]];
  tube('cord.router', [routerPlug, ...rise(routerPlug, 3), [routerPlug[0], server.routerBack[1] - 2, server.routerBack[2]], [routerPlug[0], server.routerBack[1], server.routerBack[2]]], CABLE_R, options);
  tube('cord.server', [serverPlug, ...rise(serverPlug, 3), [serverPlug[0], server.serverBack[1] - 2, server.serverBack[2]], [serverPlug[0], server.serverBack[1], server.serverBack[2]]], CABLE_R, options);
  const dock = phone.cable;
  tube('cord.phone', [phonePlug, ...rise(phonePlug, 9), [phonePlug[0] + 4, phonePlug[1] + 18, ON_BENCH], [dock[0] - 10, dock[1] - 10, ON_BENCH], [dock[0], dock[1] - 4, dock[2]], dock], CABLE_R, { ...options, bend: 6, touch: BENCH });
  return routes;
}
