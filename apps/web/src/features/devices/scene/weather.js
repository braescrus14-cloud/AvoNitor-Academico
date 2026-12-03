/**
 * Clima del croquis 3D: cuánta lluvia caía en el instante que muestra la consola y cuánto se
 * ve de lluvia y de suelo seco. Son escalas visuales, como la de la capa de humedad: no dicen
 * si un valor es bueno ni deciden nada del riego.
 */
import { moistureLevel } from './moisture';

const HOUR_MS = 3_600_000;
/**
 * Lluvia con la que el efecto se ve completo: «fuerte» desde 7,6 mm/h en la escala de la
 * American Meteorological Society. Una llovizna (0,1 mm, la resolución de Open-Meteo) se ve
 * igual, con pocas gotas.
 */
export const RAIN_FULL_MM_H = 7.6;
/** Parte del efecto que se ve con la lluvia mínima, para que una llovizna no pase inadvertida. */
const RAIN_MIN_LEVEL = 0.2;

/**
 * Lluvia de la hora observada que contiene `at` (`hour` es el final de la hora). En vivo la
 * hora en curso aún no está observada: se usa la última, si terminó hace menos de una hora.
 *
 * @param {{ hour: string, precipitation_mm: number | null }[] | undefined} hours En orden.
 * @param {number} at Milisegundos.
 * @returns {number | null} mm de esa hora, o `null` si no hay dato.
 */
export function rainAt(hours, at) {
  if (!hours?.length) return null;
  const current = hours.find((item) => {
    const end = Date.parse(item.hour);
    return end - HOUR_MS < at && at <= end;
  });
  if (current) return current.precipitation_mm;
  const last = hours[hours.length - 1];
  const sinceLast = at - Date.parse(last.hour);
  return sinceLast > 0 && sinceLast <= HOUR_MS ? last.precipitation_mm : null;
}

/**
 * Cuánto se ve la lluvia, de 0 (nada) a 1 (aguacero).
 *
 * @param {number | null} rainMm
 */
export function rainLevel(rainMm) {
  if (typeof rainMm !== 'number' || rainMm <= 0) return 0;
  return RAIN_MIN_LEVEL + (1 - RAIN_MIN_LEVEL) * Math.min(1, rainMm / RAIN_FULL_MM_H);
}

/**
 * Cuánto se ve el suelo reseco (grietas, polvo, copas pálidas), de 0 a 1. Es la escala de
 * la capa de humedad al revés: así las dos cuentan lo mismo.
 *
 * @param {number | null} soilPct
 */
export const drynessLevel = (soilPct) =>
  typeof soilPct === 'number' ? 1 - moistureLevel(soilPct) : 0;
