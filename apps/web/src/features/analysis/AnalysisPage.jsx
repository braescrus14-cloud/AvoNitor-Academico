import { useState } from 'react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { NextRunCountdown } from '@/components/ui/NextRunCountdown';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { TrendCard } from '@/components/ui/TrendCard';
import { useAnalysisRuns } from '@/hooks/useAnalysisRuns';
import { useDevices } from '@/hooks/useDevices';
import { useFarmTimeline } from '@/hooks/useFarmTimeline';
import { useLatestRecommendations } from '@/hooks/useLatestRecommendations';
import { useModelInfo } from '@/hooks/useModelInfo';
import { useWeatherToday } from '@/hooks/useWeatherToday';
import { errorReason } from '@/lib/api/client';
import { humidityChart, recommendationChart, soilChart } from '@/lib/consoleCharts';

import { useStartAnalysis } from './api';
import { AnalysisFlow } from './components/AnalysisFlow';
import { PredictionTable } from './components/PredictionTable';
import { StagePanel } from './components/StagePanel';
import { RESULT_FILTERS, countRecommended, filterRuns } from './predictions';
import './analysis.css';

const ALL_NODES = 'all';
/** Las predicciones que se traen para la tabla: el máximo que entrega la API. */
const PREDICTIONS_FETCH_LIMIT = 100;

/**
 * Análisis del modelo de riego (docs/diseno/pantallas.md, sección 8): analizar ya; el
 * recorrido de los datos por etapas (sensores, clima, modelo, resultado), cada una con sus
 * datos; la tabla paginada de predicciones con su motivo y, abajo, las últimas 24 h de
 * recomendaciones junto al suelo y al aire.
 */
export function AnalysisPage() {
  const data = useFarmTimeline('24h');
  const devices = useDevices();
  const weather = useWeatherToday();
  const latest = useLatestRecommendations();
  const model = useModelInfo();
  const [stage, setStage] = useState('result');
  const [nodeFilter, setNodeFilter] = useState(ALL_NODES);
  const [resultFilter, setResultFilter] = useState('all');
  const [stripNode, setStripNode] = useState(ALL_NODES);
  const runs = useAnalysisRuns(nodeFilter === ALL_NODES ? undefined : nodeFilter, {
    limit: PREDICTIONS_FETCH_LIMIT,
  });
  const startAnalysis = useStartAnalysis();

  const deviceList = devices.data ?? [];
  const nodeNames = Object.fromEntries(deviceList.map((device) => [device.node_id, device.name]));
  const lastReadingAt = deviceList
    .map((device) => device.latest_reading?.ts)
    .filter(Boolean)
    .sort()
    .at(-1);
  const lastRunAt = latest.data
    ?.map((run) => run.created_at)
    .sort()
    .at(-1);
  const anyOnline = deviceList.some((device) => device.online);
  const nodeOptions = [
    { value: ALL_NODES, label: 'Todos' },
    ...deviceList.map((device) => ({ value: device.node_id, label: device.name })),
  ];
  const stripNodes =
    stripNode === ALL_NODES ? data.nodes : data.nodes.filter((node) => node.node_id === stripNode);
  const stripRuns = (data.runs ?? []).filter(
    (run) =>
      Date.parse(run.created_at) >= data.from &&
      stripNodes.some((node) => node.node_id === run.node_id),
  );
  const stripCount = countRecommended(stripRuns);

  const steps = [
    { key: 'sensors', icon: 'sprout', label: 'Sensores', at: lastReadingAt, ok: anyOnline },
    {
      key: 'weather',
      icon: 'cloud',
      label: 'Clima',
      at: weather.data?.fetched_at,
      ok: Boolean(weather.data),
    },
    {
      key: 'model',
      icon: 'brain',
      label: 'Modelo',
      at: model.data ? lastRunAt : null,
      ok: Boolean(model.data),
      empty: 'Pendiente',
    },
    {
      key: 'result',
      icon: 'drop',
      label: 'Resultado',
      at: lastRunAt,
      ok: Boolean(latest.data?.length),
    },
  ];
  const stageIndex = steps.findIndex((step) => step.key === stage);

  function analyzeNow() {
    startAnalysis.mutate(undefined, {
      onSuccess: (newRuns) =>
        toast.success('Análisis terminado', {
          description: `${newRuns.length} ${newRuns.length === 1 ? 'nodo analizado' : 'nodos analizados'} con los datos más recientes.`,
        }),
      onError: (error) => toast.error('No se pudo analizar', { description: errorReason(error) }),
    });
  }

  return (
    <>
      <PageHeader
        eyebrow="Inteligencia artificial"
        title="Análisis"
        description="Qué recomienda el modelo para cada nodo y con qué datos lo decidió. Las ejecuciones nuevas aparecen solas."
      >
        <Button
          icon={startAnalysis.isPending ? 'refresh' : 'play'}
          size="lg"
          onClick={analyzeNow}
          disabled={startAnalysis.isPending || !anyOnline}
          className={startAnalysis.isPending ? 'is-spinning' : undefined}
        >
          {startAnalysis.isPending ? 'Analizando…' : 'Analizar ahora'}
        </Button>
      </PageHeader>

      <Card
        eyebrow="Recorrido del análisis"
        title="De los sensores a la recomendación"
        action={<NextRunCountdown nextRunAt={model.data?.next_run_at} />}
      >
        <AnalysisFlow
          steps={steps}
          selected={stage}
          onSelect={setStage}
          running={startAnalysis.isPending}
        />
        <div className="stage-panel">
          {/*
           * Las cuatro etapas se pintan una encima de otra y solo se ve la elegida: la caja
           * toma el alto de la más larga y la página ya no salta al cambiar de parada.
           */}
          <div className="stage-deck">
            {steps.map((step, index) => {
              const active = step.key === stage;
              return (
                <section
                  key={step.key}
                  className={active ? 'stage-deck__card is-active' : 'stage-deck__card'}
                  inert={!active}
                  aria-live={active ? 'polite' : undefined}
                >
                  <h3 className="stage-panel__title">
                    {index + 1}. {step.label}
                  </h3>
                  <StagePanel
                    stage={step.key}
                    devices={deviceList}
                    weather={weather.data}
                    model={model.data}
                    latest={latest.data ?? []}
                    nodeNames={nodeNames}
                  />
                </section>
              );
            })}
          </div>
          <div className="stage-panel__nav">
            <Button
              variant="ghost"
              size="sm"
              icon="chevronLeft"
              disabled={stageIndex === 0}
              onClick={() => setStage(steps[stageIndex - 1].key)}
            >
              {stageIndex > 0 ? steps[stageIndex - 1].label : 'Inicio'}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={stageIndex === steps.length - 1}
              onClick={() => setStage(steps[stageIndex + 1].key)}
            >
              {stageIndex < steps.length - 1 ? steps[stageIndex + 1].label : 'Fin'} →
            </Button>
          </div>
        </div>
      </Card>

      <Card eyebrow="Predicciones y recomendaciones" title="Historial de análisis">
        <div className="prediction-filters">
          <SegmentedControl
            label="Nodo"
            value={nodeFilter}
            onChange={setNodeFilter}
            options={nodeOptions}
          />
          <SegmentedControl
            label="Resultado"
            value={resultFilter}
            onChange={setResultFilter}
            options={RESULT_FILTERS}
          />
        </div>
        <QueryState
          query={runs}
          isEmpty={(items) => filterRuns(items, resultFilter).length === 0}
          emptyMessage="No hay predicciones con estos filtros."
          emptyIcon="brain"
          skeleton={{ count: 4, height: 48 }}
        >
          {(items) => (
            <PredictionTable
              key={`${nodeFilter}-${resultFilter}`}
              runs={filterRuns(items, resultFilter)}
              nodeNames={nodeNames}
            />
          )}
        </QueryState>
      </Card>

      <section className="analysis-strip" aria-label="Últimas 24 h">
        <div className="analysis-strip__head">
          <SegmentedControl
            label="Nodo de las gráficas"
            value={stripNode}
            onChange={setStripNode}
            options={nodeOptions}
          />
          <p className="muted analysis-strip__count">
            <strong className="tabular">{stripCount.total}</strong> análisis en 24 h ·{' '}
            <strong className="tabular">{stripCount.irrigate}</strong> recomendaron regar ·{' '}
            <strong className="tabular">{stripCount.skip}</strong> no
          </p>
        </div>
        <TrendCard
          title={
            stripNode === ALL_NODES
              ? 'Recomendaciones y lo que las motivó'
              : `Recomendaciones de ${nodeNames[stripNode] ?? stripNode}`
          }
          description="Arriba, lo que recomendó el modelo en cada análisis; debajo, el suelo y el aire que leyó para decidirlo."
          charts={(timeline) => {
            const ids = stripNodes.map((node) => node.node_id);
            const only = timeline.nodes.filter((node) => ids.includes(node.node_id));
            return [
              recommendationChart(timeline, only),
              soilChart(timeline, only),
              humidityChart(timeline, only),
            ];
          }}
        />
      </section>
    </>
  );
}
