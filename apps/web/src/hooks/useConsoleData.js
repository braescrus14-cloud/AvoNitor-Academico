import { nodeSnapshots } from '@/lib/timeline';

import { useConsole } from './useConsole';
import { useDevices } from './useDevices';
import { useFarmTimeline } from './useFarmTimeline';

/**
 * Estado de la consola más los datos de su ventana de tiempo y cómo estaba cada nodo en el
 * instante que se mira (en vivo o reproducido). Lo usan el mapa y los paneles, así todos
 * muestran lo mismo; las consultas se comparten por la caché.
 *
 * @returns {ReturnType<typeof useConsole> & {
 *   data: ReturnType<typeof useFarmTimeline>,
 *   devices?: object[],
 *   snapshots: ReturnType<typeof nodeSnapshots>,
 * }}
 */
export function useConsoleData() {
  const consoleState = useConsole();
  const data = useFarmTimeline(consoleState.timeline.range);
  const devices = useDevices().data;
  const snapshots = devices
    ? nodeSnapshots({
        devices,
        series: data.series,
        commands: data.commands,
        at: consoleState.timeline.at,
        live: consoleState.timeline.live,
      })
    : [];
  return { ...consoleState, data, devices, snapshots };
}
