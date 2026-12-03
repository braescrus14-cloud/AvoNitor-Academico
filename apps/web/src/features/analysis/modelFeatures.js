import { getVariable } from '@/lib/variables';

/** Las variables de clima no están en lib/variables.js porque no las mide el nodo. */
const WEATHER_FEATURE_LABELS = {
  precipitation_mm: 'Lluvia de las últimas 24 h',
  precipitation_probability_pct: 'Prob. de lluvia en 12 h',
};

/**
 * Separa las variables del modelo en las que la persona reconoce (las que mide el nodo y el
 * clima) y las calculadas a partir de ellas (`et0_24h_mm`, `hour_sin`…), que no tienen nombre
 * en la web y se cuentan en lugar de listarse.
 *
 * @param {string[]} features Nombres de `GET /analysis/model`.
 * @returns {{ labels: string[], derived: number }}
 */
export function describeModelFeatures(features) {
  const labels = features
    .map((feature) => getVariable(feature)?.label ?? WEATHER_FEATURE_LABELS[feature])
    .filter(Boolean);
  return { labels, derived: features.length - labels.length };
}
