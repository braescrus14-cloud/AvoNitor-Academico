import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useFarmPlots } from '@/features/system/api';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useDevices } from '@/hooks/useDevices';
import { errorReason } from '@/lib/api/client';
import { parseDecimalInput } from '@/lib/format';

import { useCreateFeature, useDeleteFeature, useFarmFeatures, useUpdateFeature } from './api';
import {
  averagePosition,
  editablePoints,
  geometryOf,
  recentSamples,
  worstAccuracy,
} from './capture';
import { readDraft, writeDraft } from './fieldStorage';
import { CaptureCard } from './components/CaptureCard';
import { FeatureEditor } from './components/FeatureEditor';
import { FeatureList } from './components/FeatureList';
import { SurveyPlan } from './components/SurveyPlan';
import { kindOf } from './kinds';
import { measureText } from './measures';
import { useGeolocation } from './useGeolocation';
import { shouldRetryLater, usePendingFeatures } from './usePendingFeatures';
import './survey.css';

/**
 * El aviso de lo guardado: el tipo y lo que midió la API. El tipo va en la descripción y no
 * en el título para no conjugar «guardado» o «guardada» según el tipo.
 */
const describe = (label, saved) => [label, measureText(saved)].filter(Boolean).join(': ');

const EMPTY_DRAFT = { kind: 'boundary', plot: '', node: '', name: '', spacing: '', points: [] };

/** Error del campo de distancia entre árboles, o `undefined` si está bien o vacío. */
function spacingErrorOf(text) {
  const value = parseDecimalInput(text);
  if (value === null) return undefined;
  return Number.isNaN(value) || value <= 0 ? 'Un número mayor que 0, en metros' : undefined;
}

/**
 * Levantamiento de la finca con el GPS del celular (ADR 0012): se camina la finca y se marcan
 * el lindero, los lotes, las tuberías, las válvulas, las hileras y los sitios de los nodos. La
 * API valida cada figura, la mide y advierte si algo parece un error de captura. La finca es
 * la que se ve (botón de la finca en la barra). En el celular va todo en una columna; en el escritorio el
 * plano queda a la derecha.
 */
export function SurveyPage() {
  const { farm } = useCurrentFarm();
  if (!farm) {
    return <EmptyState icon="trees" message="Cree una finca en Fincas y nodos para levantarla." />;
  }
  // Una pantalla por finca: al cambiar de finca, el borrador y lo pendiente son los de la otra.
  return <FarmSurvey key={farm.id} farm={farm} />;
}

/**
 * El levantamiento de una finca. Sin red en el campo no se pierde nada: el borrador queda en
 * este navegador mientras se marca, y lo que no se pudo enviar se envía solo al volver la red.
 *
 * @param {{ farm: { id: string, name: string, latitude?: number, longitude?: number } }} props
 */
function FarmSurvey({ farm }) {
  const farmId = farm.id;
  const features = useFarmFeatures(farmId);
  const plots = useFarmPlots(farmId);
  // Para elegir el nodo de un sitio: no hace falta refrescarlos en vivo.
  const devices = useDevices({ refetchInterval: false });
  const createFeature = useCreateFeature();
  const deleteFeature = useDeleteFeature();
  const updateFeature = useUpdateFeature();
  const [gpsOn, setGpsOn] = useState(false);
  const gps = useGeolocation(gpsOn);
  // Un borrador guardado antes de que existiera un campo nuevo (`node`) lo toma vacío.
  const [draft, setDraft] = useState(() => ({ ...EMPTY_DRAFT, ...readDraft(farmId) }));
  const [selectedId, setSelectedId] = useState(null);
  const pending = usePendingFeatures(farmId);
  // Lo que se corrige: el elemento y sus puntos válidos, que el plano dibuja punteados.
  const [editing, setEditing] = useState(null);
  const edited = editing && (features.data ?? []).find((item) => item.id === editing.id);

  useEffect(() => writeDraft(farmId, draft.points.length ? draft : null), [farmId, draft]);

  const kind = kindOf(draft.kind);
  const latest = gps.samples.at(-1);
  const recent = latest ? recentSamples(gps.samples, latest.at) : [];
  const average = averagePosition(recent);
  const spacingError = kind.spacing ? spacingErrorOf(draft.spacing) : undefined;
  const update = (changes) => setDraft((current) => ({ ...current, ...changes }));
  const addPoint = (point) =>
    setDraft((current) => ({ ...current, points: [...current.points, point] }));
  // Tocar el plano: un elemento de un solo punto (válvula, sitio de nodo) se mueve adonde se
  // tocó; los demás suman un vértice.
  const pickPoint = (point) =>
    kind.shape === 'Point' ? update({ points: [point] }) : addPoint(point);
  const anchor =
    Number.isFinite(farm.longitude) && Number.isFinite(farm.latitude)
      ? [farm.longitude, farm.latitude]
      : null;

  function save() {
    const spacing = parseDecimalInput(draft.spacing);
    const feature = {
      kind: draft.kind,
      geometry: geometryOf(kind.shape, draft.points),
      ...(draft.name.trim() && { name: draft.name.trim() }),
      // Con el nodo, el lote lo pone la API (el del nodo); mandar otro daría 422.
      ...(kind.node && draft.node
        ? { node: draft.node }
        : draft.kind !== 'boundary' && draft.plot && { plot: draft.plot }),
      properties: kind.spacing && spacing ? { spacing_m: spacing } : {},
      accuracy_m: worstAccuracy(draft.points),
      captured_at: new Date().toISOString(),
    };
    const clearDraft = () =>
      setDraft((current) => ({ ...EMPTY_DRAFT, kind: current.kind, plot: current.plot }));
    const keepForLater = () => {
      pending.add(feature);
      clearDraft();
      toast.info('Guardado en este celular', {
        description: `${kind.label}. No se pudo enviar ahora: se reintenta al volver la red o con «Enviar ahora».`,
      });
    };
    if (!navigator.onLine) {
      keepForLater();
      return;
    }
    createFeature.mutate(
      { farmId, feature },
      {
        onSuccess: (saved) => {
          clearDraft();
          setSelectedId(saved.id);
          toast.success('Guardado', { description: describe(kind.label, saved) });
          if (saved.warnings.length) {
            toast.warning('Revise lo marcado', { description: saved.warnings.join('. ') });
          }
        },
        onError: (error) =>
          shouldRetryLater(error)
            ? keepForLater()
            : toast.error('No se pudo guardar', { description: errorReason(error) }),
      },
    );
  }

  function startEditing(feature) {
    setEditing({ id: feature.id, points: editablePoints(feature.geometry) });
    setSelectedId(feature.id);
  }

  function saveCorrection(changes) {
    updateFeature.mutate(
      { farmId, featureId: edited.id, changes },
      {
        onSuccess: (saved) => {
          setEditing(null);
          toast.success('Corregido', { description: describe(kindOf(saved.kind).label, saved) });
          if (saved.warnings.length) {
            toast.warning('Revise lo marcado', { description: saved.warnings.join('. ') });
          }
        },
        onError: (error) => toast.error('No se pudo corregir', { description: errorReason(error) }),
      },
    );
  }

  function remove(feature) {
    deleteFeature.mutate(
      { farmId, featureId: feature.id },
      {
        onSuccess: () => toast.success('Borrado', { description: kindOf(feature.kind).label }),
        onError: (error) => toast.error('No se pudo borrar', { description: errorReason(error) }),
      },
    );
  }

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Levantamiento"
        description={`Camine ${farm.name} y marque con el GPS del celular el lindero, los lotes, el riego y los nodos.`}
      />
      <div className="survey">
        <div className="survey__capture">
          {pending.items.length > 0 && (
            <div className="survey-pending" role="status">
              <span>
                <strong>
                  {pending.items.length} {pending.items.length === 1 ? 'elemento' : 'elementos'} sin
                  enviar
                </strong>
                <span className="muted">Quedaron en este celular; se envían al volver la red.</span>
              </span>
              <Button
                variant="secondary"
                size="sm"
                icon="refresh"
                onClick={pending.sendAll}
                disabled={pending.isSending}
              >
                {pending.isSending ? 'Enviando…' : 'Enviar ahora'}
              </Button>
            </div>
          )}
          <CaptureCard
            draft={draft}
            onDraft={update}
            plots={plots.data ?? []}
            nodes={(devices.data ?? []).map((node) => ({
              ...node,
              taken: (features.data ?? []).some((feature) => feature.node === node.node_id),
            }))}
            gps={{
              status: gps.status,
              average,
              sampleCount: recent.length,
              onStart: () => setGpsOn(true),
            }}
            onMark={() => average && addPoint(average)}
            onAddPoint={addPoint}
            onUndo={() => update({ points: draft.points.slice(0, -1) })}
            onDiscard={() => update({ points: [] })}
            onSave={save}
            isSaving={createFeature.isPending}
            spacingError={spacingError}
          />
        </div>
        <Card eyebrow="Plano" title="Lo levantado" className="survey__plan">
          <SurveyPlan
            features={[
              ...(features.data ?? []),
              ...pending.items.map((item) => ({ id: item.localId, ...item.feature })),
            ]}
            draft={
              edited
                ? { shape: kindOf(edited.kind).shape, points: editing.points }
                : { shape: kind.shape, points: draft.points }
            }
            position={gps.status === 'ok' ? average : null}
            selectedId={selectedId}
            anchor={anchor}
            onPick={edited || gpsOn ? undefined : pickPoint}
          />
          {!edited && !gpsOn && (
            <p className="muted survey-plan__hint">
              Toque el plano para poner un punto donde lo toque, sin caminar ni escribir
              coordenadas. Para medir con precisión, use el GPS en el terreno.
            </p>
          )}
          {!edited && gpsOn && (
            <p className="muted survey-plan__hint">
              Con el GPS encendido el plano no responde a los toques: así un roce al caminar no
              mueve lo que marcó. Apáguelo para marcar tocando el plano.
            </p>
          )}
        </Card>
        <div className="survey__list">
          <QueryState
            query={features}
            isEmpty={(items) => items.length === 0}
            emptyMessage="Aún no hay nada levantado. Empiece por el lindero."
            emptyIcon="mountain"
            skeleton={{ count: 3, height: 64 }}
          >
            {(items) => (
              <FeatureList
                features={items}
                selectedId={selectedId}
                onSelect={setSelectedId}
                onDelete={remove}
                deletingId={deleteFeature.isPending ? deleteFeature.variables?.featureId : null}
                editingId={edited?.id ?? null}
                onEdit={startEditing}
                editor={
                  edited && (
                    <FeatureEditor
                      key={edited.id}
                      feature={edited}
                      onSave={saveCorrection}
                      onCancel={() => setEditing(null)}
                      onPreview={(points) => setEditing((current) => ({ ...current, points }))}
                      isPending={updateFeature.isPending}
                    />
                  )
                }
              />
            )}
          </QueryState>
        </div>
      </div>
    </>
  );
}
