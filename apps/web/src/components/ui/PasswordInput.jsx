import { useState } from 'react';

import { Icon } from './Icon';

/**
 * Campo de contraseña con el botón para mostrarla, que en el celular evita errores al
 * escribir. Recibe los atributos de `Field` y los del `input`.
 *
 * @param {import('react').InputHTMLAttributes<HTMLInputElement>} props
 */
export function PasswordInput(props) {
  const [visible, setVisible] = useState(false);
  return (
    <div className="password-input">
      <input {...props} className="input" type={visible ? 'text' : 'password'} />
      <button
        type="button"
        className="password-input__toggle"
        aria-pressed={visible}
        onClick={() => setVisible((current) => !current)}
      >
        <Icon name={visible ? 'eyeOff' : 'eye'} />
        <span className="visually-hidden">
          {visible ? 'Ocultar contraseña' : 'Mostrar contraseña'}
        </span>
      </button>
    </div>
  );
}
