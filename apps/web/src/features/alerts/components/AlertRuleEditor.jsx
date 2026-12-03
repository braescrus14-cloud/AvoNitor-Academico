import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { Switch } from '@/components/ui/Switch';
import { SEVERITY_DISPLAY } from '@/lib/alerts';
import { getVariable } from '@/lib/variables';

const SEVERITY_OPTIONS = Object.entries(SEVERITY_DISPLAY).map(([value, item]) => ({
  value,
  label: item.label,
}));

/**
 * Formulario para ajustar una regla: umbral, gravedad y si está activa. Solo envía lo que
 * cambió; el rango válido del umbral lo revisa la API y su motivo vuelve como aviso.
 *
 * @param {{
 *   rule: { metric_key: string, threshold_value: number, severity: string, is_active: boolean },
 *   onSave: (changes: object) => void,
 *   onCancel: () => void,
 *   isSaving: boolean,
 * }} props
 */
export function AlertRuleEditor({ rule, onSave, onCancel, isSaving }) {
  const [threshold, setThreshold] = useState(String(rule.threshold_value));
  const [severity, setSeverity] = useState(rule.severity);
  const [active, setActive] = useState(rule.is_active);
  const unit = getVariable(rule.metric_key)?.unit ?? '';

  const value = Number(threshold.replace(',', '.'));
  const valid = threshold.trim() !== '' && Number.isFinite(value);
  const changes = {
    ...(valid && value !== rule.threshold_value && { threshold_value: value }),
    ...(severity !== rule.severity && { severity }),
    ...(active !== rule.is_active && { is_active: active }),
  };
  const changed = Object.keys(changes).length > 0;

  function submit(event) {
    event.preventDefault();
    if (valid && changed) onSave(changes);
  }

  return (
    <form className="alert-rule-editor" onSubmit={submit}>
      <Field label={`Umbral (${unit})`} error={valid ? undefined : 'Escriba un número'}>
        {(props) => (
          <input
            {...props}
            className="input"
            inputMode="decimal"
            value={threshold}
            onChange={(event) => setThreshold(event.target.value)}
          />
        )}
      </Field>
      <div className="field">
        <span className="field__label">Gravedad</span>
        <SegmentedControl
          label="Gravedad de la alerta"
          options={SEVERITY_OPTIONS}
          value={severity}
          onChange={setSeverity}
        />
      </div>
      <div className="field">
        <span className="field__label">Activa</span>
        <Switch label="Regla activa" checked={active} onChange={setActive} />
      </div>
      <div className="row alert-rule-editor__actions">
        <Button variant="ghost" onClick={onCancel} disabled={isSaving}>
          Cancelar
        </Button>
        <Button type="submit" disabled={!valid || !changed || isSaving}>
          {isSaving ? 'Guardando…' : 'Guardar'}
        </Button>
      </div>
    </form>
  );
}
