import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { PasswordInput } from '@/components/ui/PasswordInput';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { MIN_PASSWORD_CHARS, generateTemporaryPassword } from '@/lib/passwords';
import { ROLE_DISPLAY } from '@/lib/roles';

import { FarmPicker } from './FarmPicker';

const ROLE_OPTIONS = Object.entries(ROLE_DISPLAY).map(([value, role]) => ({
  value,
  label: role.label,
  icon: role.icon,
}));

/**
 * Alta de un usuario: nombre, correo, tipo y una contraseña temporal (P-27). No hay correo de
 * invitación: el administrador la entrega en persona y la persona debe cambiarla en su primer
 * ingreso, así el administrador deja de conocerla. Un agricultor sale con sus fincas (P-29); un
 * administrador o un técnico de mantenimiento [PROVISIONAL] las ve todas y no se le asignan.
 *
 * @param {{
 *   onCreate: (user: object, reset: () => void) => void,
 *   isPending: boolean,
 *   farms: { id: string, name: string, municipality: string }[],
 * }} props
 */
export function UserForm({ onCreate, isPending, farms }) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('farmer');
  const [password, setPassword] = useState('');
  // null: aún sin tocar. Con una sola finca viene marcada, que es el caso común.
  const [pickedFarmIds, setPickedFarmIds] = useState(null);
  const farmIds = pickedFarmIds ?? (farms.length === 1 ? [farms[0].id] : []);
  const needsFarms = role === 'farmer';
  const emailError = email && !email.includes('@') ? 'Escriba un correo válido.' : undefined;
  const passwordError =
    password && password.length < MIN_PASSWORD_CHARS
      ? `Al menos ${MIN_PASSWORD_CHARS} caracteres.`
      : undefined;
  const incomplete =
    !name.trim() ||
    !email ||
    !password ||
    emailError ||
    passwordError ||
    (needsFarms && farmIds.length === 0);

  function reset() {
    setName('');
    setEmail('');
    setRole('farmer');
    setPassword('');
    setPickedFarmIds(null);
  }

  function handleSubmit(event) {
    event.preventDefault();
    if (incomplete) return;
    const farm_ids = needsFarms ? farmIds : [];
    onCreate({ name: name.trim(), email: email.trim(), role, password, farm_ids }, reset);
  }

  return (
    <form className="stack" onSubmit={handleSubmit} noValidate>
      <Field label="Nombre completo">
        {(controlProps) => (
          <input
            {...controlProps}
            className="input"
            autoComplete="off"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        )}
      </Field>
      <Field label="Correo" error={emailError}>
        {(controlProps) => (
          <input
            {...controlProps}
            className="input"
            type="email"
            inputMode="email"
            autoComplete="off"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        )}
      </Field>
      <div className="field">
        <span className="field__label">Tipo de usuario</span>
        <SegmentedControl
          label="Tipo de usuario"
          options={ROLE_OPTIONS}
          value={role}
          onChange={setRole}
        />
      </div>
      {needsFarms && <FarmPicker farms={farms} value={farmIds} onChange={setPickedFarmIds} />}
      <Field
        label="Contraseña temporal"
        error={passwordError}
        hint="Entréguesela en persona: deberá cambiarla la primera vez que entre."
      >
        {(controlProps) => (
          <div className="row">
            <PasswordInput
              {...controlProps}
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <Button
              variant="secondary"
              icon="refresh"
              onClick={() => setPassword(generateTemporaryPassword())}
            >
              Generar
            </Button>
          </div>
        )}
      </Field>
      <Button type="submit" icon="userPlus" block disabled={isPending || Boolean(incomplete)}>
        {isPending ? 'Creando…' : 'Crear usuario'}
      </Button>
    </form>
  );
}
