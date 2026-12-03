import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Field } from '@/components/ui/Field';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { SetupField } from '@/features/system/components/SetupField';

import { readyToSave } from '../capture';
import { FEATURE_KINDS, MIN_POINTS, kindOf } from '../kinds';

import { GpsPanel } from './GpsPanel';
import { ManualPoint } from './ManualPoint';

const KIND_OPTIONS = FEATURE_KINDS.map(({ kind, label, icon }) => ({ value: kind, label, icon }));
const SHAPE_WORD = { Point: 'un punto', LineString: 'una línea', Polygon: 'un contorno' };

/**
 * Lo que se está marcando: el tipo, su lote y su nombre, el GPS y los puntos. Guarda cuando
 * la figura tiene los puntos que necesita (uno, dos o tres).
 *
 * @param {{
 *   draft: { kind: string, plot: string, node: string, name: string, spacing: string,
 *     points: import('../capture').Sample[] },
 *   onDraft: (changes: object) => void,
 *   plots: { name: string }[],
 *   nodes: { node_id: string, name: string, lot?: string, taken: boolean }[],
 *   gps: { status: string, average: object | null, sampleCount: number, onStart: () => void },
 *   onMark: () => void,
 *   onAddPoint: (point: object) => void,
 *   onUndo: () => void,
 *   onDiscard: () => void,
 *   onSave: () => void,
 *   isSaving: boolean,
 *   spacingError?: string,
 * }} props `nodes`: los de la finca; `taken`, si ya tienen su sitio marcado.
 */
export function CaptureCard({
  draft,
  onDraft,
  plots,
  nodes,
  gps,
  onMark,
  onAddPoint,
  onUndo,
  onDiscard,
  onSave,
  isSaving,
  spacingError,
}) {
  const kind = kindOf(draft.kind);
  const needed = MIN_POINTS[kind.shape];
  const count = draft.points.length;
  const full = kind.shape === 'Point' && count >= 1;
  const plotMissing = kind.needsPlot && !draft.plot;
  const canSave = readyToSave(kind.shape, draft.points) && !plotMissing && !spacingError;

  return (
    <Card eyebrow="Marcar" title={kind.label} className="capture-card">
      <SegmentedControl
        label="Qué va a marcar"
        options={KIND_OPTIONS}
        value={draft.kind}
        onChange={(value) =>
          onDraft({ kind: value, points: kindOf(value).shape === kind.shape ? draft.points : [] })
        }
      />
      <p className="capture-card__hint">{kind.hint}</p>
      <div className="capture-card__fields">
        {kind.node && (
          <Field
            label="Nodo (opcional)"
            hint={draft.node ? 'El sitio va en el lote del nodo.' : undefined}
          >
            {(props) => (
              <select
                {...props}
                className="input"
                value={draft.node}
                onChange={(event) => onDraft({ node: event.target.value })}
              >
                <option value="">Todavía sin nodo</option>
                {nodes.map((node) => (
                  <option key={node.node_id} value={node.node_id} disabled={node.taken}>
                    {node.name}
                    {node.taken ? ' (ya tiene sitio)' : ''}
                  </option>
                ))}
              </select>
            )}
          </Field>
        )}
        {draft.kind !== 'boundary' && !(kind.node && draft.node) && (
          <Field
            label={kind.needsPlot ? 'Lote' : 'Lote (opcional)'}
            hint={plots.length ? undefined : 'Los lotes se crean en Fincas y nodos.'}
          >
            {(props) => (
              <select
                {...props}
                className="input"
                value={draft.plot}
                onChange={(event) => onDraft({ plot: event.target.value })}
              >
                <option value="">{kind.needsPlot ? 'Elija el lote' : 'De toda la finca'}</option>
                {plots.map((plot) => (
                  <option key={plot.name} value={plot.name}>
                    {plot.name}
                  </option>
                ))}
              </select>
            )}
          </Field>
        )}
        <SetupField
          label="Nombre (opcional)"
          value={draft.name}
          onChange={(name) => onDraft({ name })}
        />
        {kind.spacing && (
          <SetupField
            label="Distancia entre árboles (m)"
            value={draft.spacing}
            onChange={(spacing) => onDraft({ spacing })}
            error={spacingError}
            placeholder="7"
            inputMode="decimal"
          />
        )}
      </div>
      <GpsPanel {...gps} onMark={onMark} disabled={full} />
      {!full && <ManualPoint onAdd={onAddPoint} />}
      <div className="capture-card__progress" aria-live="polite">
        {count === 0
          ? `Marque ${SHAPE_WORD[kind.shape]}: ${needed} ${needed === 1 ? 'punto' : 'puntos'} como mínimo.`
          : `${count} ${count === 1 ? 'punto marcado' : 'puntos marcados'}${
              count < needed ? `; faltan ${needed - count}.` : '.'
            }`}
      </div>
      <div className="capture-card__actions">
        <Button variant="ghost" icon="history" onClick={onUndo} disabled={count === 0}>
          Deshacer
        </Button>
        <Button variant="ghost" icon="close" onClick={onDiscard} disabled={count === 0}>
          Descartar
        </Button>
        <Button icon="check" onClick={onSave} disabled={!canSave || isSaving}>
          {isSaving ? 'Guardando…' : 'Guardar'}
        </Button>
      </div>
    </Card>
  );
}
