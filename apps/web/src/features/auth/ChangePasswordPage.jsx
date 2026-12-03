import { motion } from 'motion/react';
import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';
import { PasswordInput } from '@/components/ui/PasswordInput';
import { clearSession, passwordChangeRequired } from '@/lib/auth/session';
import { MIN_PASSWORD_CHARS } from '@/lib/passwords';
import { errorReason } from '@/lib/api/client';

import { useChangePassword } from './api';
import { BrandPanel } from './components/BrandPanel';
import { passwordProblem } from './passwordRules';
import './auth.css';

/** nginx y la API cortan los intentos fallidos repetidos. */
const HTTP_TOO_MANY_REQUESTS = 429;
const HTTP_BAD_REQUEST = 400;

/**
 * Cambio de contraseña (`docs/diseno/pantallas.md`, sección 1.1). Quien entra con la
 * contraseña temporal que le dio el administrador llega aquí sin poder ir a otra pantalla
 * (`RequireSession`); al cambiarla vuelve a donde iba.
 */
export function ChangePasswordPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const change = useChangePassword();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const temporary = passwordChangeRequired();

  const problem = passwordProblem({ current, next, confirm });

  function handleSubmit(event) {
    event.preventDefault();
    setSubmitted(true);
    if (problem) return;
    change.mutate(
      { current_password: current, new_password: next },
      { onSuccess: () => navigate(location.state?.from ?? '/', { replace: true }) },
    );
  }

  // La API explica en español por qué no aceptó el cambio (400 y 429); lo demás es la red.
  const apiError =
    change.error &&
    ([HTTP_BAD_REQUEST, HTTP_TOO_MANY_REQUESTS].includes(change.error.status)
      ? errorReason(change.error)
      : 'No se pudo conectar con el servidor. Revise la señal e intente de nuevo.');

  return (
    <main className="login">
      <BrandPanel />

      <motion.form
        className="login__form"
        onSubmit={handleSubmit}
        noValidate
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
      >
        <div className="login__mobile-brand">
          <Logo size={48} />
        </div>
        <div className="stack-sm">
          <span className="eyebrow">{temporary ? 'Primer ingreso' : 'Su cuenta'}</span>
          <h1>{temporary ? 'Cree su contraseña' : 'Cambiar contraseña'}</h1>
          <p className="muted">
            {temporary
              ? 'Entró con la contraseña temporal que le dio el administrador. Escriba una nueva para seguir.'
              : 'Escriba la contraseña actual y la nueva.'}
          </p>
        </div>

        <Field label={temporary ? 'Contraseña temporal' : 'Contraseña actual'}>
          {(controlProps) => (
            <PasswordInput
              {...controlProps}
              autoComplete="current-password"
              required
              value={current}
              onChange={(event) => setCurrent(event.target.value)}
            />
          )}
        </Field>

        <Field label="Contraseña nueva" hint={`Al menos ${MIN_PASSWORD_CHARS} caracteres.`}>
          {(controlProps) => (
            <PasswordInput
              {...controlProps}
              autoComplete="new-password"
              required
              value={next}
              onChange={(event) => setNext(event.target.value)}
            />
          )}
        </Field>

        <Field label="Repita la contraseña nueva">
          {(controlProps) => (
            <PasswordInput
              {...controlProps}
              autoComplete="new-password"
              required
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
            />
          )}
        </Field>

        <Button type="submit" size="lg" iconAfter="arrowRight" block disabled={change.isPending}>
          {change.isPending ? 'Guardando…' : 'Guardar y continuar'}
        </Button>

        {((submitted && problem) || apiError) && (
          <p className="field__error" role="alert">
            <Icon name="alert" size={16} /> {(submitted && problem) || apiError}
          </p>
        )}

        <Button variant="ghost" block onClick={clearSession}>
          Salir sin cambiarla
        </Button>
      </motion.form>
    </main>
  );
}
