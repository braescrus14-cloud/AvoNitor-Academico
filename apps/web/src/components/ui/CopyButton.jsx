import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from './Button';

// Cuánto se ve «Copiado» en el botón antes de volver a su texto.
const COPIED_FEEDBACK_MS = 2000;

/**
 * Botón que copia un texto al portapapeles y lo confirma en el mismo botón. Si el navegador no
 * deja copiar (sin HTTPS o sin permiso), lo dice para que la persona copie a mano.
 *
 * @param {{
 *   text: string,
 *   children: import('react').ReactNode,
 *   what?: string,
 * } & import('react').ComponentProps<typeof Button>} props `what` nombra lo copiado en el aviso.
 */
export function CopyButton({ text, children, what = 'el texto', ...buttonProps }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), COPIED_FEEDBACK_MS);
    } catch (error) {
      toast.error(`No se pudo copiar ${what}`, {
        description: 'Manténgalo presionado y elija «Copiar».',
      });
      console.warn('No se pudo copiar al portapapeles', error);
    }
  }

  return (
    <Button icon={copied ? 'check' : 'report'} onClick={copy} {...buttonProps}>
      {copied ? 'Copiado' : children}
    </Button>
  );
}
