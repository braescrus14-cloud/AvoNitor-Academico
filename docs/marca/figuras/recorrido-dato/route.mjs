/**
 * Recorrido del dato por la maqueta, en el orden de «Cómo funciona»:
 *
 *   Mide     la sonda → su cable → el nodo → la antena
 *   Analiza  por el aire al router → cable de red → el servidor
 *   Riega    de vuelta al router → por el aire al nodo → cable de la válvula → el solenoide
 *   Avisa    el nodo reporta → router → servidor → router → por el aire al celular
 *
 * Por los cables el dato sigue la ruta real del cable; entre antenas va por el aire en un
 * arco. La ruta se entrega ya proyectada: una polilínea en pantalla y dónde queda cada
 * estación sobre ella.
 */
import { G } from '../comun/kit.mjs';
import { at } from './draw.mjs';

/** Altura del arco por el aire sobre la recta entre las dos antenas. */
const AIR_RISE = 26;
const AIR_STEPS = 28;

/** Arco por el aire de `from` a `to` (curva cuadrática que sube `AIR_RISE`). */
function air(from, to) {
  const lift = G.add3(G.lerp3(from, to, 0.5), [0, 0, AIR_RISE]);
  return Array.from({ length: AIR_STEPS + 1 }, (_, i) => {
    const t = i / AIR_STEPS;
    return G.add3(G.add3(G.mul3(from, (1 - t) ** 2), G.mul3(lift, 2 * t * (1 - t))), G.mul3(to, t ** 2));
  });
}

const reversed = (points) => [...points].reverse();

/**
 * @param {{ node: object, valve: object, server: object, phone: object }} parts Puntos vivos.
 * @param {Record<string, number[][]>} routes Rutas de los cables (`cables()`).
 * @returns {{ points: number[][], stations: number[] }} Ruta en 3D e índice de cada estación.
 */
export function dataRoute({ node, valve, server, phone }, routes) {
  const [antenna, antennaB] = server.antennas;
  const box = G.add3(node.glands.valve.end, [0, -10, 0]);
  const intoNode = [node.antenna, [node.antenna[0], node.antenna[1], box[2] + 6], box];
  const intoRouter = (tip) => [tip, [tip[0], tip[1], server.routerPort[2] + 2], server.routerPort];
  const toServer = [...routes.ethernet, server.port, server.anchor];
  const fromServer = reversed(toServer);

  const measure = [...routes.probe1, box, ...reversed(intoNode)];
  const analyse = [...air(node.antenna, antenna), ...intoRouter(antenna), ...toServer];
  const irrigate = [...fromServer, ...reversed(intoRouter(antenna)), ...air(antenna, node.antenna), ...intoNode, ...routes.valve, valve.anchor];
  const alert = [...reversed(routes.valve), ...reversed(intoNode), ...air(node.antenna, antenna), ...intoRouter(antenna), ...toServer, ...fromServer, ...reversed(intoRouter(antennaB)), ...air(antennaB, phone.anchor)];

  // Cada estación queda donde termina el tramo que llega a ella; la primera, al principio.
  const points = [];
  const stations = [0];
  for (const leg of [measure, analyse, irrigate, alert]) {
    for (const point of leg) {
      const last = points.at(-1);
      if (!last || G.len3(G.sub3(point, last)) > 1e-6) points.push(point);
    }
    if (leg !== measure) stations.push(points.length - 1);
  }
  return { points, stations };
}

/**
 * Proyecta la ruta: el atributo `d` de la polilínea, el punto de pantalla de cada estación
 * y su largo sobre la ruta. El largo se mide aquí, sobre los mismos puntos redondeados del
 * `d`, porque la ruta pasa varias veces por el mismo sitio (el servidor, el cable de la
 * válvula) y buscarlo en la página por cercanía podría dar con la vuelta equivocada.
 *
 * @param {{ points: number[][], stations: number[] }} route
 * @returns {{ d: string, stations: number[][], lengths: number[] }}
 */
export function routeOnScreen({ points, stations }) {
  const round = (value) => Math.round(value * 10) / 10;
  const flat = points.map((point) => at(point).map(round));
  const d = flat.map(([x, y], i) => `${i ? 'L' : 'M'}${x} ${y}`).join('');
  const along = [0];
  for (let i = 1; i < flat.length; i += 1) along.push(along[i - 1] + Math.hypot(flat[i][0] - flat[i - 1][0], flat[i][1] - flat[i - 1][1]));
  return { d, stations: stations.map((index) => flat[index]), lengths: stations.map((index) => along[index]) };
}
