/**
 * Cómo se anuncia cada estado de un nodo (`kitStateOf`), con palabra e ícono además del
 * color. Lo usan la planilla y la ficha del nodo.
 */
export const NODE_STATUS_DISPLAY = {
  online: { tone: 'ok', icon: 'wifi', label: 'En línea' },
  stale: { tone: 'warning', icon: 'clock', label: 'Sin datos recientes' },
  offline: { tone: 'danger', icon: 'wifiOff', label: 'Sin conexión' },
};
