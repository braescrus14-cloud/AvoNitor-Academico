import { useQuery } from '@tanstack/react-query';

import { apiFetch } from '@/lib/api/client';
import { LIVE_REFRESH_MS } from '@/lib/live';

/**
 * Fincas del usuario con su ubicación (`GET /farms`). La usan el marco de la app, el panel
 * y la pantalla de finca.
 */
export const useFarms = () =>
  useQuery({
    queryKey: ['farms'],
    queryFn: () => apiFetch('/farms'),
    // De esta lista depende el resto de consultas: si falla, se reintenta al ritmo en vivo.
    refetchInterval: (query) => (query.state.status === 'error' ? LIVE_REFRESH_MS : false),
  });
