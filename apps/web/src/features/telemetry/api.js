import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiDownload, apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

import { datasetPath } from './dataset';

/**
 * Últimos registros manuales de pH (`GET /telemetry/manual-readings`).
 *
 * @param {number} [limit=10]
 */
export const useManualPhReadings = (limit = 10) => {
  const { farm, isReady } = useCurrentFarm();
  const path = `/telemetry/manual-readings?variable=soil_ph&limit=${limit}`;
  return useQuery({
    queryKey: ['telemetry', 'manual-readings', 'soil_ph', farm?.id, limit],
    queryFn: () => apiFetch(withFarm(path, farm?.id)),
    enabled: isReady,
  });
};

/** Guarda una medición manual de pH y refresca la lista y el histórico. */
export const useCreatePhReading = () => {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: (reading) =>
      apiFetch(withFarm('/telemetry/manual-readings', farm?.id), {
        method: 'POST',
        body: JSON.stringify({ ...reading, variable: 'soil_ph' }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['telemetry'] }),
  });
};

/**
 * Descarga en CSV las lecturas, el clima y los riegos por hora de un nodo
 * (`GET /datasets/irrigation`).
 *
 * @returns Mutación que recibe `{ nodeId, range }` y resuelve con el nombre del archivo.
 */
export const useDownloadDataset = () => {
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: ({ nodeId, range }) =>
      apiDownload(withFarm(datasetPath(nodeId, range), farm?.id), `avonitor-${nodeId}.csv`),
  });
};

const calibrationPath = (nodeId, farmId) =>
  withFarm(`/telemetry/soil-calibration?node_id=${encodeURIComponent(nodeId)}`, farmId);

/**
 * Calibración de la sonda del suelo de un nodo (`GET /telemetry/soil-calibration`, ADR 0015).
 *
 * @param {string} nodeId
 */
export const useSoilCalibration = (nodeId) => {
  const { farm, isReady } = useCurrentFarm();
  return useQuery({
    queryKey: ['telemetry', 'soil-calibration', farm?.id, nodeId],
    queryFn: () => apiFetch(calibrationPath(nodeId, farm?.id)),
    enabled: isReady && Boolean(nodeId),
  });
};

/**
 * Corrige a mano la calibración (`PUT`, con `{ dry_adc, wet_adc }`) o vuelve a la automática
 * (`DELETE`, sin valores). Refresca la calibración y las lecturas, que se recalculan.
 *
 * @param {string} nodeId
 */
export const useChangeSoilCalibration = (nodeId) => {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: (values) =>
      apiFetch(calibrationPath(nodeId, farm?.id), {
        method: values ? 'PUT' : 'DELETE',
        ...(values && { body: JSON.stringify(values) }),
      }),
    onSuccess: () => queryClient.invalidateQueries(),
  });
};
