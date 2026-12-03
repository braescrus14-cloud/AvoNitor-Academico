/**
 * Estado con el que se dibuja el kit de un nodo (`features/devices/kit`): el color del LED,
 * hasta dónde llega el agua en los vidrios y si la tierra se ve mojada. Solo traduce lo que
 * ya dice `GET /devices`; no decide si el nodo está bien.
 */

/** Tono del LED: verde en línea, ámbar con lecturas viejas, rojo sin conexión. */
const LED_TONES = { online: 'ok', stale: 'warning', offline: 'danger' };

/**
 * @param {{
 *   online: boolean,
 *   valve_open?: boolean,
 *   latest_reading?: { soil_moisture_pct?: number | null, stale?: boolean } | null,
 * }} device Un elemento de `GET /devices`.
 * @returns {{ status: 'online' | 'stale' | 'offline', led: string, soil: number | null, irrigating: boolean }}
 *   `soil` de 0 a 1, o `null` sin lectura; `led` es el nombre del token de color.
 */
export function kitStateOf(device) {
  const reading = device.latest_reading ?? null;
  const status = !device.online ? 'offline' : reading?.stale ? 'stale' : 'online';
  const pct = reading?.soil_moisture_pct;
  return {
    status,
    led: LED_TONES[status],
    soil: typeof pct === 'number' ? Math.min(Math.max(pct, 0), 100) / 100 : null,
    irrigating: Boolean(device.valve_open),
  };
}

/**
 * Variables CSS que lee la figura (`node-kit.css`). Sin lectura de suelo el vidrio queda sin
 * agua, en vez de inventar un nivel.
 *
 * @param {ReturnType<typeof kitStateOf>} state
 * @returns {Record<string, string | number>}
 */
export function kitStyleOf(state) {
  return {
    '--kit-led': `var(--${state.led})`,
    '--kit-soil': state.soil ?? 0,
    '--kit-irrigating': state.irrigating ? 1 : 0,
  };
}
