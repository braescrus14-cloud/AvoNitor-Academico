/**
 * Textos de los valores de contracts/schemas/irrigation-command.v1.json, más `pending`, que
 * es el estado de la API mientras espera el ack del nodo (docs/diseno/datos-api.md).
 */
export const ORIGIN_LABELS = {
  manual: 'Desde la app',
  automatic: 'Automático',
  schedule: 'Programado',
};

export const COMMAND_STATUS_DISPLAY = {
  pending: { label: 'Enviando', tone: 'info', icon: 'info' },
  accepted: { label: 'En curso', tone: 'info', icon: 'drop' },
  completed: { label: 'Completado', tone: 'ok', icon: 'check' },
  rejected: { label: 'Rechazado', tone: 'danger', icon: 'close' },
};

/**
 * Cómo terminó un riego (`end_reason` de la API, RF-17) cuando no lo dice el ack: un riego
 * apagado a mano o vencido solo tiene `accepted` o ningún ack, y sin esto seguiría
 * pareciendo «En curso» o «Enviando». `completed` y `rejected` ya los cuenta el estado.
 */
export const END_REASON_DISPLAY = {
  stopped_by_user: { label: 'Apagado', tone: 'off', icon: 'valve' },
  safety_timeout: { label: 'Corte de seguridad', tone: 'warning', icon: 'shield' },
  invalid_readings: { label: 'Cortado: lecturas inválidas', tone: 'warning', icon: 'alert' },
  rain: { label: 'Cortado por lluvia', tone: 'off', icon: 'rain' },
  node_offline: { label: 'Cortado: nodo sin conexión', tone: 'warning', icon: 'wifiOff' },
  expired: { label: 'Sin respuesta del nodo', tone: 'warning', icon: 'clock' },
  failed: { label: 'Falló', tone: 'danger', icon: 'close' },
};

/**
 * Etiqueta de una orden del historial: la razón de cierre si la orden ya terminó, si no el
 * estado del ack.
 *
 * @param {{ status: string, end_reason?: string | null }} command Orden de la API.
 * @returns {{ label: string, tone: string, icon: string }}
 */
export function commandDisplay(command) {
  return END_REASON_DISPLAY[command.end_reason] ?? COMMAND_STATUS_DISPLAY[command.status];
}
