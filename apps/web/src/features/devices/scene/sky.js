/**
 * Luz del croquis según la hora que muestra la consola: al reproducir un día se ve salir y
 * ponerse el sol sobre la finca. Es una aproximación para el trópico (sol de 6:00 a 18:00).
 */

const SUNRISE_H = 6;
const DAYLIGHT_H = 12;
/** Distancia del sol a la finca en la escena, en metros. */
const SUN_DISTANCE_M = 400;
/** Altura del sol (0–1) por debajo de la cual el cielo se pinta de atardecer. */
const DUSK_BELOW = 0.3;
/**
 * De noche la consola se sigue usando (la mitad de cada día), así que el terreno debe leerse:
 * una luna fija y más luz ambiental la dejan nocturna pero legible. Valores de ajuste visual.
 */
const MOON_INTENSITY = 0.8;
const NIGHT_AMBIENT_BOOST = 0.3;

/**
 * @param {number} at Instante en ms.
 * @returns {{
 *   elevation: number,
 *   sunPosition: [number, number, number],
 *   sunIntensity: number,
 *   ambientIntensity: number,
 *   moonPosition: [number, number, number],
 *   moonIntensity: number,
 *   sky: { day: number, dusk: number, night: number },
 * }} `elevation` va de −1 (medianoche) a 1 (mediodía); `sky` son pesos que suman 1.
 */
export function lightAt(at) {
  const date = new Date(at);
  const hour = date.getHours() + date.getMinutes() / 60;
  const phase = ((hour - SUNRISE_H) / DAYLIGHT_H) * Math.PI;
  const elevation = Math.sin(phase);
  const lifted = Math.max(elevation, 0.08);
  const sunPosition = [
    Math.cos(phase) * SUN_DISTANCE_M,
    lifted * SUN_DISTANCE_M,
    -0.35 * SUN_DISTANCE_M,
  ];
  const daylight = Math.min(1, Math.max(0, elevation / DUSK_BELOW));
  const night = Math.min(1, Math.max(0, -elevation / 0.25));
  const dusk = Math.max(0, 1 - daylight - night);
  return {
    elevation,
    sunPosition,
    sunIntensity: Math.max(0, Math.min(2.6, elevation * 3.2)),
    ambientIntensity: 0.32 + Math.max(0, elevation) * 0.55 + night * NIGHT_AMBIENT_BOOST,
    // Alta y del lado opuesto al sol, para que el relieve tenga sombra suave de noche.
    moonPosition: [-0.4 * SUN_DISTANCE_M, 0.7 * SUN_DISTANCE_M, 0.35 * SUN_DISTANCE_M],
    moonIntensity: night * MOON_INTENSITY,
    sky: { day: daylight, dusk, night },
  };
}
