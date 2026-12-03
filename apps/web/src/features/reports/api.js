import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiDownload, apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';

/** Reportes generados, el más reciente primero (`GET /reports`). */
export const useReports = () =>
  useQuery({ queryKey: ['reports'], queryFn: () => apiFetch('/reports') });

/**
 * Un reporte con su resumen calculado por el core (`GET /reports/{id}`).
 *
 * @param {string} reportId
 */
export const useReport = (reportId) =>
  useQuery({
    queryKey: ['reports', reportId],
    queryFn: () => apiFetch(`/reports/${reportId}`),
    enabled: Boolean(reportId),
  });

/**
 * Genera un reporte (`POST /reports`).
 *
 * @returns Mutación que recibe `{ title, from, to, node_ids }`.
 */
export const useCreateReport = () => {
  const queryClient = useQueryClient();
  const { farm } = useCurrentFarm();
  return useMutation({
    mutationFn: (report) =>
      apiFetch(withFarm('/reports', farm?.id), { method: 'POST', body: JSON.stringify(report) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reports'] }),
  });
};

/**
 * Descarga el resumen de un reporte en CSV (`GET /reports/{id}/csv`).
 *
 * @returns Mutación que recibe el id del reporte y resuelve con el nombre del archivo.
 */
export const useDownloadReport = () =>
  useMutation({
    mutationFn: (reportId) =>
      apiDownload(`/reports/${reportId}/csv`, `avonitor-reporte-${reportId}.csv`),
  });
