/**
 * Captura de puntos con el GPS del celular para el levantamiento de la finca. Solo arma lo que
 * se envía a la API (GeoJSON en `[longitud, latitud]`); la validez de la figura, el área y las
 * advertencias las calcula el core.
 */

import { MIN_POINTS } from './kinds';

/**
 * Lecturas que se promedian al marcar un punto: las de los últimos segundos. Quedarse quieto
 * unos segundos y promediar reduce el salto de una lectura suelta.
 */
export const SAMPLE_WINDOW_MS = 10_000;

/**
 * Precisión que se considera buena o aceptable para marcar, en metros. El margen del GPS que
 * usa el core para las advertencias es 5 m (`SURVEY_TOLERANCE_M`). Peor que 10 m, el ADR 0012
 * pide avisar antes de marcar: el punto puede caer en el lote vecino. [PROVISIONAL]: se ajusta
 * con lo que dé el GPS en la finca piloto.
 */
export const GOOD_ACCURACY_M = 5;
export const FAIR_ACCURACY_M = 10;

/**
 * @typedef {{ lon: number, lat: number, accuracy_m: number | null, at?: number }} Sample
 */

/**
 * Lecturas de los últimos `SAMPLE_WINDOW_MS` hasta `nowMs`.
 *
 * @param {Sample[]} samples
 * @param {number} nowMs
 * @returns {Sample[]}
 */
export function recentSamples(samples, nowMs) {
  return samples.filter((sample) => nowMs - sample.at <= SAMPLE_WINDOW_MS);
}

/**
 * Promedio de las lecturas, pesado por 1/precisión² (la lectura de 3 m pesa nueve veces más
 * que una de 9 m). La precisión del promedio es la media pesada de las precisiones: las
 * lecturas seguidas del GPS fallan hacia el mismo lado, así que promediar no la mejora tanto
 * como si fueran independientes. `null` sin lecturas.
 *
 * @param {Sample[]} samples
 * @returns {Sample | null}
 */
export function averagePosition(samples) {
  if (samples.length === 0) return null;
  const weights = samples.map((sample) => 1 / Math.max(sample.accuracy_m ?? 1, 1) ** 2);
  const total = weights.reduce((sum, weight) => sum + weight, 0);
  const mean = (pick) => samples.reduce((sum, s, i) => sum + pick(s) * weights[i], 0) / total;
  return {
    lon: mean((s) => s.lon),
    lat: mean((s) => s.lat),
    accuracy_m: mean((s) => s.accuracy_m ?? 0),
  };
}

/**
 * Qué tan buena es la precisión, para el color y el texto del panel del GPS.
 *
 * @param {number | null | undefined} accuracyM
 * @returns {'good' | 'fair' | 'poor' | 'none'}
 */
export function accuracyLevel(accuracyM) {
  if (accuracyM == null) return 'none';
  if (accuracyM <= GOOD_ACCURACY_M) return 'good';
  return accuracyM <= FAIR_ACCURACY_M ? 'fair' : 'poor';
}

/**
 * La figura GeoJSON de los puntos marcados. Un polígono se cierra repitiendo el primer punto.
 *
 * @param {'Point' | 'LineString' | 'Polygon'} shape
 * @param {Sample[]} points
 * @returns {{ type: string, coordinates: any }}
 */
export function geometryOf(shape, points) {
  const positions = points.map((point) => [point.lon, point.lat]);
  if (shape === 'Point') return { type: 'Point', coordinates: positions[0] };
  if (shape === 'LineString') return { type: 'LineString', coordinates: positions };
  return { type: 'Polygon', coordinates: [[...positions, positions[0]]] };
}

/**
 * Si ya hay puntos suficientes para la figura.
 *
 * @param {'Point' | 'LineString' | 'Polygon'} shape
 * @param {Sample[]} points
 */
export function readyToSave(shape, points) {
  return points.length >= MIN_POINTS[shape];
}

/**
 * La peor precisión entre los puntos marcados con GPS (la que se guarda con el elemento). Los
 * que se escribieron a mano no tienen precisión. `null` si ninguno la tiene.
 *
 * @param {Sample[]} points
 * @returns {number | null}
 */
export function worstAccuracy(points) {
  const known = points.map((point) => point.accuracy_m).filter((value) => value != null);
  return known.length === 0 ? null : Math.round(Math.max(...known) * 100) / 100;
}

/**
 * Los puntos de una figura guardada, para corregirlos: un polígono sin el punto que lo cierra
 * (al guardar, `geometryOf` lo vuelve a cerrar). No llevan precisión.
 *
 * @param {{ type: string, coordinates: any }} geometry
 * @returns {Sample[]}
 */
export function editablePoints(geometry) {
  const toSample = ([lon, lat]) => ({ lon, lat, accuracy_m: null });
  if (geometry.type === 'Point') return [toSample(geometry.coordinates)];
  if (geometry.type === 'LineString') return geometry.coordinates.map(toSample);
  return geometry.coordinates[0].slice(0, -1).map(toSample);
}
