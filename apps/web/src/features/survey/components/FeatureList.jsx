import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Icon } from '@/components/ui/Icon';

import { kindOf } from '../kinds';
import { measureText } from '../measures';

/**
 * Lo levantado en la finca, con sus medidas y sus advertencias. Tocar un elemento lo resalta
 * en el plano. **Corregir** abre el editor en la misma fila (`editor`, solo en la que se
 * edita) y borrar pide confirmación ahí mismo.
 *
 * @param {{
 *   features: object[],
 *   selectedId: string | null,
 *   onSelect: (id: string | null) => void,
 *   onDelete: (feature: object) => void,
 *   deletingId: string | null,
 *   editingId: string | null,
 *   onEdit: (feature: object) => void,
 *   editor: import('react').ReactNode,
 * }} props
 */
export function FeatureList({
  features,
  selectedId,
  onSelect,
  onDelete,
  deletingId,
  editingId,
  onEdit,
  editor,
}) {
  return (
    <ul className="feature-list">
      {features.map((feature) => (
        <FeatureItem
          key={feature.id}
          feature={feature}
          selected={feature.id === selectedId}
          onSelect={() => onSelect(feature.id === selectedId ? null : feature.id)}
          onDelete={() => onDelete(feature)}
          deleting={feature.id === deletingId}
          onEdit={() => onEdit(feature)}
          editor={feature.id === editingId ? editor : null}
        />
      ))}
    </ul>
  );
}

function FeatureItem({ feature, selected, onSelect, onDelete, deleting, onEdit, editor }) {
  const [confirming, setConfirming] = useState(false);
  const kind = kindOf(feature.kind);
  const measures = measureText(feature);
  const place = [feature.name, feature.node, feature.plot].filter(Boolean).join(' · ');

  return (
    <li className={`feature-item${selected ? ' is-selected' : ''}`}>
      <button
        type="button"
        className="feature-item__main"
        aria-pressed={selected}
        onClick={onSelect}
      >
        <span className={`feature-item__icon feature-item__icon--${feature.kind}`}>
          <Icon name={kind.icon} size={18} />
        </span>
        <span className="feature-item__text">
          <strong>{kind.label}</strong>
          {place && <span className="muted">{place}</span>}
          {measures && <span className="feature-item__measures">{measures}</span>}
        </span>
      </button>
      {feature.warnings.length > 0 && (
        <ul className="feature-item__warnings">
          {feature.warnings.map((warning) => (
            <li key={warning}>
              <Icon name="alert" size={14} /> {warning}
            </li>
          ))}
        </ul>
      )}
      {editor}
      <div className="feature-item__actions" hidden={Boolean(editor)}>
        {confirming ? (
          <>
            <Button variant="danger" size="sm" icon="trash" onClick={onDelete} disabled={deleting}>
              {deleting ? 'Borrando…' : 'Sí, borrar'}
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
              Cancelar
            </Button>
          </>
        ) : (
          <>
            <Button variant="ghost" size="sm" icon="edit" onClick={onEdit}>
              Corregir
            </Button>
            <Button variant="ghost" size="sm" icon="trash" onClick={() => setConfirming(true)}>
              Borrar
            </Button>
          </>
        )}
      </div>
    </li>
  );
}
