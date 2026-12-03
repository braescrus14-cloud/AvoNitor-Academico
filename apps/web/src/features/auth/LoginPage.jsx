import { motion } from 'motion/react';
import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { Icon } from '@/components/ui/Icon';
import { Logo } from '@/components/ui/Logo';
import { PasswordInput } from '@/components/ui/PasswordInput';
import { USE_MOCKS } from '@/lib/api/client';
import { getSession } from '@/lib/auth/session';
import { PRIVACY_PATH, TERMS_PATH } from '@/lib/legal';
import { ROLE_DISPLAY } from '@/lib/roles';

import { useLogin } from './api';
import { BrandPanel } from './components/BrandPanel';
import './auth.css';

const HTTP_UNAUTHORIZED = 401;
/** nginx corta los intentos de inicio de sesión repetidos (nginx.conf.template). */
const HTTP_TOO_MANY_REQUESTS = 429;
const LOGIN_ERRORS = {
  [HTTP_UNAUTHORIZED]: 'Correo o contraseña incorrectos.',
  [HTTP_TOO_MANY_REQUESTS]: 'Demasiados intentos. Espere un minuto y vuelva a intentarlo.',
};
/**
 * Cuentas de demostración, una por tipo de usuario, solo para el modo simulado: el
 * simulador acepta cualquier contraseña y toma el rol del correo, así que no son
 * credenciales reales ni existen en ningún servidor.
 */
const DEMO_ACCOUNTS = [
  { role: 'farmer', email: 'agricultor@avonitor.example', password: 'demo' },
  { role: 'admin', email: 'admin@avonitor.example', password: 'demo' },
];

/** Pantalla de inicio de sesión (docs/diseno/pantallas.md, sección 1). */
export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const login = useLogin();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');

  // Al entrar, la sesión se guarda antes de navegar y esta pantalla se vuelve a pintar: el
  // destino debe ser el mismo, o se pierde la ruta a la que iba la persona.
  if (getSession()) return <Navigate to={location.state?.from ?? '/'} replace />;

  function signIn(credentials) {
    login.mutate(credentials, {
      onSuccess: () => navigate(location.state?.from ?? '/', { replace: true }),
    });
  }

  function handleSubmit(event) {
    event.preventDefault();
    signIn({ email: email.trim(), password });
  }

  function enterWithDemo({ email: demoEmail, password: demoPassword }) {
    setEmail(demoEmail);
    setPassword(demoPassword);
    signIn({ email: demoEmail, password: demoPassword });
  }

  const errorMessage =
    LOGIN_ERRORS[login.error?.status] ??
    (login.error && 'No se pudo conectar con el servidor. Revise la señal e intente de nuevo.');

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
        <Link to="/inicio" className="back-link">
          <Icon name="chevronLeft" size={18} /> Conocer AvoNitor
        </Link>
        <div className="login__mobile-brand">
          <Logo size={48} />
        </div>
        <div className="stack-sm">
          <span className="eyebrow">Bienvenido</span>
          <h1>Entre a su finca</h1>
          <p className="muted">Use la cuenta que le asignó la coordinación.</p>
        </div>

        {USE_MOCKS && (
          <div className="demo-hint" role="note">
            <Icon name="sparkles" size={20} />
            <p>
              <strong>Modo demostración.</strong> Los datos son simulados y sirve cualquier correo y
              contraseña. Entre con un tipo de usuario:
            </p>
            <div className="demo-hint__accounts">
              {DEMO_ACCOUNTS.map((account) => {
                const role = ROLE_DISPLAY[account.role];
                return (
                  <button
                    key={account.role}
                    type="button"
                    className="demo-account"
                    onClick={() => enterWithDemo(account)}
                    disabled={login.isPending}
                  >
                    <span className={`demo-account__icon demo-account__icon--${account.role}`}>
                      <Icon name={role.icon} size={20} />
                    </span>
                    <span>
                      <strong>{role.label}</strong>
                      <small>{account.email}</small>
                    </span>
                    <Icon name="arrowRight" size={18} />
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <Field label="Correo electrónico">
          {(controlProps) => (
            <input
              {...controlProps}
              className="input"
              type="email"
              autoComplete="username"
              inputMode="email"
              placeholder="nombre@finca.co"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          )}
        </Field>

        <Field label="Contraseña">
          {(controlProps) => (
            <PasswordInput
              {...controlProps}
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          )}
        </Field>

        <Button
          type="submit"
          size="lg"
          iconAfter="arrowRight"
          block
          disabled={login.isPending || !email || !password}
        >
          {login.isPending ? 'Ingresando…' : 'Ingresar'}
        </Button>

        {errorMessage && (
          <p className="field__error" role="alert">
            <Icon name="alert" size={16} /> {errorMessage}
          </p>
        )}

        <p className="muted login__legal">
          Al ingresar acepta los <Link to={TERMS_PATH}>términos y condiciones</Link> y la{' '}
          <Link to={PRIVACY_PATH}>política de tratamiento de datos personales</Link>.
        </p>
      </motion.form>
    </main>
  );
}
