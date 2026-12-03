import { useSyncExternalStore } from 'react';

import { getSelectedFarmId, subscribeSelectedFarm } from '@/lib/currentFarm';

import { useFarms } from './useFarms';

/**
 * La finca que se ve (la elegida en el botón de la finca, o la primera) y la lista completa.
 * Los hooks de datos la usan para pedir solo lo de esa finca.
 *
 * @returns {{
 *   farm: { id: string, name: string, municipality: string, latitude: number,
 *     longitude: number } | undefined,
 *   farms: object[],
 *   isReady: boolean,
 * }} `isReady` es `true` cuando ya se sabe qué finca es (o que no hay ninguna). Sigue en `true`
 *   si falla un refresco: con la lista en caché lo demás no deja de actualizarse.
 */
export function useCurrentFarm() {
  const farms = useFarms();
  const selectedId = useSyncExternalStore(subscribeSelectedFarm, getSelectedFarmId);
  const list = farms.data ?? [];
  const farm = list.find((item) => item.id === selectedId) ?? list[0];
  return { farm, farms: list, isReady: farms.data !== undefined };
}
