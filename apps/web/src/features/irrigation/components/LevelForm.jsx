import { useId, useState } from 'react';

import { Button } from '@/components/ui/Button';

/**
 * Registro a mano del agua que hay en la fuente (varilla del pozo o regla del tanque). La
 * medición queda con la hora de ahora; la API rechaza una que pase la capacidad.
 *
 * @param {{
 *   capacityL: number | null,
 *   isPending: boolean,
 *   onSubmit: (level: { level_l: number, measured_at: string }) => void,
 * }} props
 */
export function LevelForm({ capacityL, isPending, onSubmit }) {
  const id = useId();
  const [liters, setLiters] = useState('');
  const value = Number(liters);
  const valid = liters !== '' && value >= 0 && (capacityL == null || value <= capacityL);

  function submit(event) {
    event.preventDefault();
    if (!valid) return;
    onSubmit({ level_l: value, measured_at: new Date().toISOString() });
    setLiters('');
  }

  return (
    <form className="level-form" onSubmit={submit}>
      <label htmlFor={id}>Agua medida ahora (litros)</label>
      <div className="level-form__row">
        <input
          id={id}
          className="input"
          type="number"
          inputMode="decimal"
          min="0"
          max={capacityL ?? undefined}
          step="any"
          value={liters}
          onChange={(event) => setLiters(event.target.value)}
          placeholder={capacityL ? `0 a ${capacityL}` : 'Litros'}
        />
        <Button type="submit" variant="secondary" disabled={!valid || isPending}>
          Registrar
        </Button>
      </div>
    </form>
  );
}
