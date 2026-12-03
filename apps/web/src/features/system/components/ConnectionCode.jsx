import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { CopyButton } from '@/components/ui/CopyButton';

/**
 * Lo que sale de preparar el código (ADR 0014): el acceso que se crea una vez en el broker
 * (solo con TLS: el broker local no pide usuario) y el código para pegar en el portal del nodo.
 * La contraseña se ve solo si se pide.
 *
 * @param {{ prepared: { username: string, password: string, tls: boolean, code: string } }} props
 */
export function ConnectionCode({ prepared }) {
  const [showPassword, setShowPassword] = useState(false);

  return (
    <>
      {prepared.tls && (
        <div className="connect-block">
          <h3>Dé acceso al nodo en el servidor</h3>
          <p className="muted">
            En la consola de EMQX: <b>Access Control › Authentication</b>. Si el usuario ya existe,
            edítelo y cambie la contraseña; si no, tóquelo en <b>+ Add</b>.
          </p>
          <dl className="connect-secret">
            <dt>Usuario</dt>
            <dd>
              <code>{prepared.username}</code>
              <CopyButton text={prepared.username} what="el usuario" variant="ghost" size="sm">
                Copiar
              </CopyButton>
            </dd>
            <dt>Contraseña</dt>
            <dd>
              <code>{showPassword ? prepared.password : '•'.repeat(12)}</code>
              <Button
                variant="ghost"
                size="sm"
                icon={showPassword ? 'eyeOff' : 'eye'}
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? 'Ocultar' : 'Ver'}
              </Button>
              <CopyButton text={prepared.password} what="la contraseña" variant="ghost" size="sm">
                Copiar
              </CopyButton>
            </dd>
          </dl>
        </div>
      )}
      <div className="connect-block">
        <h3>Copie el código</h3>
        <p className="muted">
          Cópielo ahora: al conectar el celular a la red del nodo se queda sin internet.
        </p>
        <textarea
          className="input connect-code"
          readOnly
          rows={3}
          value={prepared.code}
          aria-label="Código de conexión"
          onFocus={(event) => event.target.select()}
        />
        <CopyButton text={prepared.code} what="el código" block>
          Copiar código
        </CopyButton>
      </div>
    </>
  );
}
