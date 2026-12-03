import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { apiFetch } from '@/lib/api/client';
import { withFarm } from '@/lib/currentFarm';
import { LIVE_REFRESH_MS } from '@/lib/live';

// El proveedor se consulta cada hora; 10 min basta para ver la hora nueva poco después.
const WEATHER_HOURS_REFRESH_MS = 10 * 60_000;

/**
 * Usuarios autorizados (`GET /users`). Solo para el administrador del sistema.
 *
 * @param {{ enabled?: boolean }} [options] `enabled: false` no hace la consulta.
 */
export const useUsers = ({ enabled = true } = {}) =>
  useQuery({ queryKey: ['users'], queryFn: () => apiFetch('/users'), enabled });

/** Crea un usuario como invitado (`POST /users`); la contraseña la pone la persona. */
export const useCreateUser = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (user) => apiFetch('/users', { method: 'POST', body: JSON.stringify(user) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });
};

/**
 * Reemplaza las fincas de un agricultor (`PUT /users/{id}/farms`). Las que no vayan dejan de
 * verse de inmediato.
 */
export const useSetUserFarms = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, farmIds }) =>
      apiFetch(`/users/${userId}/farms`, {
        method: 'PUT',
        body: JSON.stringify({ farm_ids: farmIds }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });
};

/**
 * Edita el nombre, el correo, el rol o las fincas de un usuario (`PATCH /users/{id}`). Solo
 * se envía lo que cambió; las reglas del rol las revisa la API.
 */
export const useUpdateUser = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, changes }) =>
      apiFetch(`/users/${userId}`, { method: 'PATCH', body: JSON.stringify(changes) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });
};

/** Elimina un usuario (`DELETE /users/{id}`). */
export const useDeleteUser = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (userId) => apiFetch(`/users/${userId}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  });
};

/**
 * Salud de cada nodo, sensor y actuador (`GET /system/sensors`), al ritmo en vivo: así se
 * ve caer un nodo o perderse lecturas mientras pasa.
 */
export const useSensorHealth = () =>
  useQuery({
    queryKey: ['system', 'sensors'],
    queryFn: () => apiFetch('/system/sensors'),
    refetchInterval: LIVE_REFRESH_MS,
  });

/**
 * Horas de lluvia y ET0 guardadas de la finca que se ve (`GET /weather/hours`), entre dos
 * horas en punto. Se renuevan cada 10 min: el proveedor se consulta cada hora.
 *
 * @param {number} fromMs
 * @param {number} toMs
 */
export const useWeatherHours = (fromMs, toMs) => {
  const { farm } = useCurrentFarm();
  const params = new URLSearchParams({
    from: new Date(fromMs).toISOString(),
    to: new Date(toMs).toISOString(),
  });
  return useQuery({
    queryKey: ['weather', 'hours', farm?.id, fromMs, toMs],
    queryFn: () => apiFetch(withFarm(`/weather/hours?${params}`, farm?.id)),
    enabled: Boolean(farm),
    refetchInterval: WEATHER_HOURS_REFRESH_MS,
  });
};

/**
 * Pronóstico de las próximas 24 h con el que decide el riego (`GET /weather/forecast`), de la
 * finca que se ve. `forecast` es `null` si la finca aún no tiene. Se renueva como las horas.
 */
export const useWeatherForecast = () => {
  const { farm } = useCurrentFarm();
  return useQuery({
    queryKey: ['weather', 'forecast', farm?.id],
    queryFn: () => apiFetch(withFarm('/weather/forecast', farm?.id)),
    enabled: Boolean(farm),
    refetchInterval: WEATHER_HOURS_REFRESH_MS,
  });
};

/** Estado del servicio climático y sus últimas consultas (`GET /system/weather-service`). */
export const useWeatherService = () =>
  useQuery({
    queryKey: ['system', 'weather-service'],
    queryFn: () => apiFetch('/system/weather-service'),
  });

/**
 * Hace una consulta de prueba al servicio climático (`POST /system/weather-service/check`).
 * Si el proveedor falla, la API responde 502 pero la consulta queda registrada: se vuelve a
 * pedir el estado para que la falla aparezca en la lista y en el porcentaje.
 */
export const useCheckWeatherService = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiFetch('/system/weather-service/check', { method: 'POST' }),
    onSuccess: (service) => queryClient.setQueryData(['system', 'weather-service'], service),
    onError: () => queryClient.invalidateQueries({ queryKey: ['system', 'weather-service'] }),
  });
};

/** Crea una finca (`POST /farms`, solo admin); la API le pone las reglas de alerta por defecto. */
export const useCreateFarm = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (farm) => apiFetch('/farms', { method: 'POST', body: JSON.stringify(farm) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['farms'] }),
  });
};

/**
 * Edita el nombre, el municipio o la ubicación de una finca (`PATCH /farms/{id}`). El
 * identificador no se cambia: sus nodos lo tienen configurado.
 */
export const useUpdateFarm = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ farmId, changes }) =>
      apiFetch(`/farms/${farmId}`, { method: 'PATCH', body: JSON.stringify(changes) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['farms'] }),
  });
};

/**
 * Lotes de una finca con su variedad (`GET /farms/{farm_id}/plots`).
 *
 * @param {string} farmId
 */
export const useFarmPlots = (farmId) =>
  useQuery({
    queryKey: ['farms', farmId, 'plots'],
    queryFn: () => apiFetch(`/farms/${farmId}/plots`),
  });

/** Agrega un lote (`POST /farms/{farm_id}/plots`, solo admin). Recibe `{ farmId, plot }`. */
export const useCreatePlot = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ farmId, plot }) =>
      apiFetch(`/farms/${farmId}/plots`, { method: 'POST', body: JSON.stringify(plot) }),
    onSuccess: (_plot, { farmId }) =>
      queryClient.invalidateQueries({ queryKey: ['farms', farmId, 'plots'] }),
  });
};

/**
 * Cambia el nombre, el área o la variedad de un lote (`PATCH /farms/{id}/plots/{name}`, solo
 * admin). Los nodos se vuelven a pedir: muestran el nombre de su lote.
 */
export const useUpdatePlot = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ farmId, plotName, changes }) =>
      apiFetch(`/farms/${farmId}/plots/${encodeURIComponent(plotName)}`, {
        method: 'PATCH',
        body: JSON.stringify(changes),
      }),
    onSuccess: (_plot, { farmId }) => {
      queryClient.invalidateQueries({ queryKey: ['farms', farmId, 'plots'] });
      queryClient.invalidateQueries({ queryKey: ['devices'] });
    },
  });
};

/** Borra un lote sin nodos (`DELETE /farms/{id}/plots/{name}`, solo admin). */
export const useDeletePlot = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ farmId, plotName }) =>
      apiFetch(`/farms/${farmId}/plots/${encodeURIComponent(plotName)}`, { method: 'DELETE' }),
    onSuccess: (_result, { farmId }) =>
      queryClient.invalidateQueries({ queryKey: ['farms', farmId, 'plots'] }),
  });
};

/** Registra un nodo en un lote (`POST /devices`, solo admin). */
export const useCreateNode = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (node) => apiFetch('/devices', { method: 'POST', body: JSON.stringify(node) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['devices'] }),
  });
};

/**
 * Edita un nodo (`PATCH /devices/{node_id}`, solo admin): nombre, lote o ubicación. Recibe
 * `{ farmId, nodeId, changes }`; `farm_id` desambigua un nodo con el mismo id en otra finca.
 */
export const useUpdateNode = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ farmId, nodeId, changes }) =>
      apiFetch(`/devices/${nodeId}?${new URLSearchParams({ farm_id: farmId })}`, {
        method: 'PATCH',
        body: JSON.stringify(changes),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['devices'] }),
  });
};

/** Componentes que puede llevar un nodo, con sus especificaciones (`GET /system/kit-catalog`). */
export const useKitCatalog = () =>
  useQuery({
    queryKey: ['system', 'kit-catalog'],
    queryFn: () => apiFetch('/system/kit-catalog'),
    // El catálogo sale del código del core: no cambia mientras la página está abierta.
    staleTime: Infinity,
  });

/** Kit de sensores de cada nodo activo (`GET /system/kits`). */
export const useNodeKits = () =>
  useQuery({ queryKey: ['system', 'kits'], queryFn: () => apiFetch('/system/kits') });

/**
 * Reemplaza el kit de un nodo (`PUT /system/kits/{node_id}?farm_id=`). Recibe
 * `{ nodeId, farmId, items }`; `farmId` evita la ambigüedad si dos fincas usan el mismo id.
 */
export const useSetKit = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ nodeId, farmId, items }) =>
      apiFetch(`/system/kits/${nodeId}?farm_id=${encodeURIComponent(farmId)}`, {
        method: 'PUT',
        body: JSON.stringify({ items }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['system', 'kits'] }),
  });
};

/**
 * Prepara el código de conexión de un nodo (`POST /devices/{id}/connection-code`, ADR 0014).
 * Cada llamada da una contraseña nueva; la respuesta no se guarda en ninguna caché.
 */
export const usePrepareConnectionCode = () =>
  useMutation({
    mutationFn: ({ farmId, nodeId }) =>
      apiFetch(withFarm(`/devices/${nodeId}/connection-code`, farmId), { method: 'POST' }),
  });

/**
 * Prueba en vivo de la conexión de un nodo (`GET /devices/{id}/connection-check`), cada 5 s.
 * Con `since` (cuando se preparó el código) solo cuenta lo que llegó después.
 *
 * @param {string} farmId
 * @param {string} nodeId
 * @param {string} [since] Fecha ISO.
 */
export const useConnectionCheck = (farmId, nodeId, since) => {
  const query = new URLSearchParams({ farm_id: farmId, ...(since && { since }) });
  return useQuery({
    queryKey: ['connection-check', farmId, nodeId, since ?? null],
    queryFn: () => apiFetch(`/devices/${nodeId}/connection-check?${query}`),
    refetchInterval: LIVE_REFRESH_MS,
  });
};
