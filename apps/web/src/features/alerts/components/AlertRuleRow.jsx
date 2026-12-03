import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { ruleParts, severityDisplay } from '@/lib/alerts';

import { AlertRuleEditor } from './AlertRuleEditor';

/**
 * Tarjeta compacta de una regla de alerta: el nombre con su gravedad (o «Inactiva») debajo,
 * la variable que mira con el umbral en grande y «Ajustar». «Ajustar» solo aparece si la API dice que quien mira puede editarla
 * (`editable`); el formulario se abre a lo ancho de la cuadrícula.
 *
 * @param {{
 *   rule: { id: string, name: string, metric_key: string, operator: string, threshold_value: number, severity: string, is_active: boolean, editable: boolean },
 *   onSave: (changes: object, close: () => void) => void,
 *   isSaving: boolean,
 * }} props `onSave` recibe con qué cerrar el formulario cuando la API confirma.
 */
export function AlertRuleRow({ rule, onSave, isSaving }) {
  const [editing, setEditing] = useState(false);
  const severity = severityDisplay(rule.severity);
  const parts = ruleParts(rule);

  return (
    <li
      className={['alert-rule', !rule.is_active && 'is-inactive', editing && 'is-editing']
        .filter(Boolean)
        .join(' ')}
    >
      <div className="alert-rule__head">
        <span className={`alert-rule__icon alert-rule__icon--${severity.tone}`}>
          <Icon name={parts.icon} size={16} />
        </span>
        <strong>{rule.name}</strong>
        {rule.is_active ? (
          <StatusBadge tone={severity.tone}>{severity.label}</StatusBadge>
        ) : (
          <StatusBadge tone="off">Inactiva</StatusBadge>
        )}
      </div>
      <p className="alert-rule__condition">
        <span className="muted">{parts.label}</span>{' '}
        <strong className="tabular">{parts.threshold}</strong>
      </p>
      <div className="alert-rule__foot">
        {rule.editable && !editing && (
          <Button variant="secondary" size="sm" icon="target" onClick={() => setEditing(true)}>
            Ajustar
          </Button>
        )}
      </div>
      {editing && (
        <AlertRuleEditor
          rule={rule}
          isSaving={isSaving}
          onCancel={() => setEditing(false)}
          onSave={(changes) => onSave(changes, () => setEditing(false))}
        />
      )}
    </li>
  );
}
