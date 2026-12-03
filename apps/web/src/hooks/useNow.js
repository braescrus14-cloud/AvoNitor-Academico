import { useEffect, useState } from 'react';

/**
 * Hora actual que se actualiza cada `intervalMs`. Sirve para cuentas regresivas: el reloj
 * se lee en un efecto y no durante el render, que debe ser puro.
 *
 * @param {number} [intervalMs=1000]
 * @returns {number} Marca de tiempo en milisegundos.
 */
export function useNow(intervalMs = 1000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), intervalMs);
    return () => clearInterval(timer);
  }, [intervalMs]);
  return now;
}
