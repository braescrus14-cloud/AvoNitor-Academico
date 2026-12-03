/** Periodos del filtro del histórico; solo calculan fechas, no consultan nada. */
const HOUR_MS = 3_600_000;

/** Periodo de las últimas lecturas crudas, que se actualiza solo (`GET /telemetry/recent`). */
export const LIVE_PRESET = 'live';

/** Atajos de periodo de docs/diseno/pantallas.md (sección 3), más la vista en vivo. */
export const PERIOD_PRESETS = [
  { value: LIVE_PRESET, label: 'En vivo', icon: 'live' },
  { value: '24h', label: '24 h', spanMs: 24 * HOUR_MS },
  { value: '7d', label: '7 días', spanMs: 7 * 24 * HOUR_MS },
  { value: '30d', label: '30 días', spanMs: 30 * 24 * HOUR_MS },
  { value: 'custom', label: 'Fechas' },
];

/**
 * Rango en ISO 8601 para un atajo, contado hacia atrás desde ahora.
 *
 * @param {string} presetValue Uno de PERIOD_PRESETS salvo `custom`.
 * @returns {{ from: string, to: string }}
 * @throws {RangeError} Si el atajo no existe o no tiene un rango fijo (`live`, `custom`).
 */
export function rangeFromPreset(presetValue) {
  const preset = PERIOD_PRESETS.find((item) => item.value === presetValue);
  if (!preset?.spanMs) throw new RangeError(`El periodo «${presetValue}» no tiene un rango fijo`);
  const to = new Date();
  return { from: new Date(to.getTime() - preset.spanMs).toISOString(), to: to.toISOString() };
}
