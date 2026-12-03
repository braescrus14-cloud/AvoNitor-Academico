/**
 * Órdenes de riego del simulador: encender, apagar y la salvaguarda que cierra la válvula al
 * cumplir `duration_s`. Las usan las rutas de riego y el modo automático del motor en vivo.
 */
import { formatNumber } from '@/lib/format';

import { waterFor } from './mockData';
import { addAlert, nodeName } from './mockEvents';

function buildCommand(nodeId, { action, durationS, origin, requestedBy, status }, now) {
  return {
    command_id: crypto.randomUUID(),
    node_id: nodeId,
    action,
    duration_s: action === 'start' ? durationS : null,
    origin,
    issued_at: now.toISOString(),
    // El simulador confirma al instante; en el sistema real llega con el ack del nodo.
    status,
    detail: null,
    requested_by: requestedBy,
    water_volume_l: null,
  };
}

/** Segundos que de verdad corrió el agua: si se apagó antes, es menos que `duration_s`. */
function elapsedS(command, now) {
  const seconds = Math.round((now - new Date(command.issued_at)) / 1000);
  return Math.min(command.duration_s, Math.max(0, seconds));
}

/**
 * Abre la válvula de un nodo por `durationS` segundos.
 *
 * @returns {object} La orden registrada.
 */
export function startIrrigation(state, nodeId, { durationS, origin, requestedBy }, now) {
  const command = buildCommand(
    nodeId,
    { action: 'start', durationS, origin, requestedBy, status: 'accepted' },
    now,
  );
  state.commands.unshift(command);
  const endsAt = new Date(now.getTime() + durationS * 1000);
  state.irrigationSettings[nodeId].active_command = { ...command, ends_at: endsAt.toISOString() };
  return command;
}

/** Apagado manual: registra la orden y cierra el riego en curso. */
export function stopIrrigation(state, nodeId, requestedBy, now) {
  // El apagado no queda "en curso": con el ack del nodo ya está cumplido.
  const command = buildCommand(
    nodeId,
    { action: 'stop', origin: 'manual', requestedBy, status: 'completed' },
    now,
  );
  state.commands.unshift(command);
  completeActiveCommand(state, nodeId, now);
  return command;
}

/** Litros que lleva el riego en curso según el caudalímetro (de ejemplo). */
export function activeWaterL(activeCommand, now) {
  return waterFor(elapsedS(activeCommand, now));
}

/** Imita la salvaguarda del nodo: la válvula se cierra sola al cumplir duration_s. */
export function expireFinishedIrrigation(state, now) {
  for (const [nodeId, settings] of Object.entries(state.irrigationSettings)) {
    const active = settings.active_command;
    if (active && new Date(active.ends_at) <= now) {
      completeActiveCommand(state, nodeId, new Date(active.ends_at));
    }
  }
}

function completeActiveCommand(state, nodeId, now) {
  const settings = state.irrigationSettings[nodeId];
  if (!settings.active_command) return;
  const started = state.commands.find(
    (item) => item.command_id === settings.active_command.command_id,
  );
  if (started) {
    const seconds = elapsedS(started, now);
    started.status = 'completed';
    started.water_volume_l = waterFor(seconds);
    settings.water_today_l =
      Math.round((settings.water_today_l + started.water_volume_l) * 10) / 10;
    if (started.origin === 'automatic') {
      addAlert(
        state,
        {
          nodeId,
          severity: 'info',
          title: 'Riego automático completado',
          description: `El ${nodeName(state, nodeId)} regó ${Math.round(seconds / 60)} min y aplicó ${formatNumber(started.water_volume_l, 1)} L (caudal de ejemplo).`,
        },
        now,
      );
    }
  }
  settings.active_command = null;
}
