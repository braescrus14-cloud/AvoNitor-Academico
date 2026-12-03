import { formatNumber } from '@/lib/format';

/**
 * Lo que la API midió de un elemento, en una línea: «1,23 ha · 452 m», «66 m · 10 árboles».
 * Un punto no tiene medidas: devuelve `''`.
 *
 * @param {{ area_ha: number | null, length_m: number | null, tree_count: number | null }} feature
 * @returns {string}
 */
export function measureText(feature) {
  const parts = [];
  if (feature.area_ha != null) parts.push(`${formatNumber(feature.area_ha, 2)} ha`);
  if (feature.length_m != null) parts.push(`${formatNumber(feature.length_m)} m`);
  if (feature.tree_count != null) {
    parts.push(`${feature.tree_count} ${feature.tree_count === 1 ? 'árbol' : 'árboles'}`);
  }
  return parts.join(' · ');
}
