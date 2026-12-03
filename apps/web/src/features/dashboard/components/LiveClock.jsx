import { useNow } from '@/hooks/useNow';

const clockFormat = new Intl.DateTimeFormat('es-CO', {
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
});

/**
 * Reloj con segundos del encabezado del panel: deja ver de un vistazo que la pantalla está
 * viva y a qué hora se están leyendo los datos.
 */
export function LiveClock() {
  const now = useNow();
  return (
    <time className="live-clock tabular" dateTime={new Date(now).toISOString()}>
      {clockFormat.format(now)}
    </time>
  );
}
