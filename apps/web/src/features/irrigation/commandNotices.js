import { formatTime } from '@/lib/format';

/**
 * Textos del aviso que sale al mandar una orden de riego. La API solo la registra y el
 * ingestor la envía al nodo (ADR 0008): la válvula cambia cuando el nodo confirma con su ack,
 * no cuando la API responde. Por eso el aviso dice «enviado», nunca «encendido» ni «cerrada»;
 * el estado real lo muestra la tarjeta de la válvula al llegar la confirmación.
 */

/**
 * @param {string} endsAt Hora ISO en que el riego se apagaría solo.
 * @returns {{ title: string, description: string }}
 */
export function startNotice(endsAt) {
  return {
    title: 'Riego enviado al nodo',
    description: `Se enciende cuando el nodo lo confirme y se apagará sola a las ${formatTime(endsAt)}`,
  };
}

/** @returns {{ title: string, description: string }} */
export function stopNotice() {
  return {
    title: 'Apagado enviado',
    description: 'La válvula se cierra cuando el nodo lo confirme',
  };
}
