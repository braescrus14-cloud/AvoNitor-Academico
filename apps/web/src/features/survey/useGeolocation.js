import { useEffect, useState } from 'react';

import { SAMPLE_WINDOW_MS } from './capture';

// Sin respuesta del GPS en este tiempo se avisa; el celular sigue intentando.
const POSITION_TIMEOUT_MS = 20_000;
// Código de `GeolocationPositionError` cuando la persona no dio el permiso.
const PERMISSION_DENIED = 1;

/**
 * @typedef {'off' | 'waiting' | 'ok' | 'denied' | 'unavailable' | 'insecure' | 'unsupported'} GpsStatus
 */

/** Por qué este navegador no puede dar la ubicación, o `null` si puede. */
function unsupportedReason() {
  // El navegador solo da la ubicación en HTTPS o en localhost.
  if (!window.isSecureContext) return 'insecure';
  return 'geolocation' in navigator ? null : 'unsupported';
}

/**
 * Sigue la posición del celular mientras `active` es `true`, con la máxima precisión. Guarda
 * las lecturas de los últimos segundos para promediarlas al marcar. La posición no sale del
 * navegador hasta que se marca un punto y se guarda el elemento.
 *
 * @param {boolean} active
 * @returns {{ status: GpsStatus, samples: import('./capture').Sample[], error: string | null }}
 */
export function useGeolocation(active) {
  const [state, setState] = useState({ samples: [], failure: null, error: null });
  const reason = unsupportedReason();

  useEffect(() => {
    if (!active || reason) return undefined;
    const watchId = navigator.geolocation.watchPosition(
      (position) => {
        const sample = {
          lon: position.coords.longitude,
          lat: position.coords.latitude,
          accuracy_m: position.coords.accuracy,
          at: position.timestamp,
        };
        setState((current) => ({
          failure: null,
          error: null,
          samples: [
            ...current.samples.filter((item) => sample.at - item.at <= SAMPLE_WINDOW_MS),
            sample,
          ],
        }));
      },
      (error) =>
        setState((current) => ({
          ...current,
          failure: error.code === PERMISSION_DENIED ? 'denied' : 'unavailable',
          error: error.message,
        })),
      { enableHighAccuracy: true, maximumAge: 0, timeout: POSITION_TIMEOUT_MS },
    );
    return () => navigator.geolocation.clearWatch(watchId);
  }, [active, reason]);

  let status = 'off';
  if (active) status = reason ?? state.failure ?? (state.samples.length ? 'ok' : 'waiting');
  return { status, samples: state.samples, error: state.error };
}
