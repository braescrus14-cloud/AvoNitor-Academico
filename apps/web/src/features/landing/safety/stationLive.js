/**
 * Lo que se mueve en la figura «Estación de riego» (station.svg): qué marca cada aguja, qué
 * LED se enciende y cómo se dibujan agujas, paletas y gotas con la misma cámara isométrica
 * con la que se generó la figura. Todo es puro para poder probarlo sin navegador.
 */

/** Unidad de la cámara del kit de /anatomy: un punto del mundo mide `scale·√1,6` px. */
const ISO_UNIT = Math.sqrt(1.6);
const DEG = Math.PI / 180;
const TURN = 2 * Math.PI;

/**
 * Presión de la línea de ejemplo. Con la válvula cerrada el manómetro marca la presión de la
 * red; al abrir, la pérdida por el caudal la baja un poco. Son valores ilustrativos de una
 * red doméstica, no medidas del banco.
 */
export const LINE_BAR_CLOSED = 2.5;
export const LINE_BAR_FLOWING = 2.1;
/** Vueltas por segundo de las paletas del flujómetro mientras corre el agua. */
export const FLOW_TURNS_PER_S = 1.6;
/** Gotas que caen a la vez del gotero y lo que tarda cada una en llegar a la tierra. */
export const DROP_COUNT = 3;
export const DROP_FALL_S = 0.9;
const BLADE_COUNT = 6;
const DROP_RADIUS_PX = 1.5;

/**
 * Proyecta un punto del mundo (x, y en el banco; z hacia arriba) a la pantalla del SVG.
 *
 * @param {[number, number, number]} point
 * @param {{ origin: [number, number], scale: number, azimuth: number, elevation: number }} projection
 * @returns {[number, number]}
 */
export function project([x, y, z], { origin, scale, azimuth, elevation }) {
  const [sinA, cosA] = [Math.sin(azimuth * DEG), Math.cos(azimuth * DEG)];
  const [sinE, cosE] = [Math.sin(elevation * DEG), Math.cos(elevation * DEG)];
  const unit = scale * ISO_UNIT;
  return [
    origin[0] + (x * sinA - y * cosA) * unit,
    origin[1] + ((x * cosA + y * sinA) * sinE - z * cosE) * unit,
  ];
}

/** Punto a `radius` del centro de un cuadrante horizontal; el ángulo 0 apunta a −y. */
function onDial([cx, cy, cz], angle, radius) {
  return [cx + Math.sin(angle) * radius, cy - Math.cos(angle) * radius, cz];
}

const fixed = (value) => Math.round(value * 10) / 10;
const segment = (a, b) => `M${fixed(a[0])} ${fixed(a[1])}L${fixed(b[0])} ${fixed(b[1])}`;
const clamp01 = (value) => Math.min(1, Math.max(0, value));

/**
 * Trazo de una aguja: de la cola, al otro lado del eje, a la punta.
 *
 * @param {{ centre: [number, number, number], length: number, tail: number }} dial
 * @param {number} angle Radianes desde el cero del cuadrante, en sentido horario.
 * @param {Parameters<typeof project>[1]} projection
 * @returns {string} Atributo `d` del `<path>`.
 */
export function needlePath(dial, angle, projection) {
  const tail = project(onDial(dial.centre, angle + Math.PI, dial.tail), projection);
  const tip = project(onDial(dial.centre, angle, dial.length), projection);
  return segment(tail, tip);
}

/** Ángulo del manómetro para una presión en bar, sin salirse de su escala. */
export function gaugeAngle(bar, gauge) {
  return gauge.from + clamp01(bar / gauge.maxBar) * gauge.span;
}

/** Ángulo del temporizador para los minutos que faltan; da la vuelta en `spanMin`. */
export function timerAngle(minutes, timer) {
  return clamp01(minutes / timer.spanMin) * TURN;
}

/**
 * Paletas del flujómetro vistas por su ventana: rayos del cubo al borde de la rueda.
 *
 * @param {{ centre: [number, number, number], hub: number, blade: number }} flow
 * @param {number} turn Giro de la rueda en vueltas.
 */
export function bladesPath(flow, turn, projection) {
  return Array.from({ length: BLADE_COUNT }, (_, index) => {
    const angle = (turn + index / BLADE_COUNT) * TURN;
    return segment(
      project(onDial(flow.centre, angle, flow.hub), projection),
      project(onDial(flow.centre, angle, flow.blade), projection),
    );
  }).join('');
}

/**
 * Una gota a medio camino entre el gotero y la tierra. Cae con aceleración constante, así
 * que `progress` (0 a 1 del tiempo de caída) recorre la altura al cuadrado.
 *
 * @param {{ from: [number, number, number], to: [number, number, number] }} drop
 * @returns {string} Lágrima con la punta hacia arriba.
 */
export function dropPath(drop, progress, projection) {
  const fall = clamp01(progress) ** 2;
  const point = drop.from.map((start, axis) => start + (drop.to[axis] - start) * fall);
  const [x, y] = project(point, projection);
  const r = DROP_RADIUS_PX;
  return (
    `M${fixed(x)} ${fixed(y - 2.4 * r)}` +
    `C${fixed(x + 1.1 * r)} ${fixed(y - 0.6 * r)} ${fixed(x + r)} ${fixed(y + r)} ${fixed(x)} ${fixed(y + r)}` +
    `C${fixed(x - r)} ${fixed(y + r)} ${fixed(x - 1.1 * r)} ${fixed(y - 0.6 * r)} ${fixed(x)} ${fixed(y - 2.4 * r)}Z`
  );
}

/**
 * Lo que la figura debe mostrar en un instante del guion de «Riego seguro».
 *
 * @param {ReturnType<typeof import('../safetyTimeline').safetyFrame>} frame
 * @param {number} orderMinutes Duración de la orden de ejemplo.
 * @returns {{
 *   bar: number,
 *   minutes: number,
 *   flowing: number,
 *   wet: number,
 *   wifi: 'booting' | 'online' | 'offline',
 *   relay: 'on' | 'off',
 * }} `flowing` y `wet` van de 0 a 1 y la figura los suaviza.
 */
export function stationTargets(frame, orderMinutes) {
  return {
    bar: frame.valveOpen ? LINE_BAR_FLOWING : LINE_BAR_CLOSED,
    minutes: frame.remaining === null ? 0 : frame.remaining * orderMinutes,
    flowing: frame.valveOpen ? 1 : 0,
    wet: frame.valveOpen ? 1 : 0,
    wifi: frame.booting ? 'booting' : frame.online ? 'online' : 'offline',
    relay: frame.valveOpen ? 'on' : 'off',
  };
}

/**
 * Seguimiento exponencial: acerca `current` a `target` sin depender de los cuadros por
 * segundo. Con `dt = tau` recorre el 63 % de la distancia.
 */
export function follow(current, target, dt, tau) {
  return target + (current - target) * Math.exp(-dt / tau);
}
