import { useState } from 'react';

import { Card } from '@/components/ui/Card';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { useConsole } from '@/hooks/useConsole';
import { useDevices } from '@/hooks/useDevices';
import { SENSOR_VARIABLES, getVariable } from '@/lib/variables';

import { ChipGroup } from './components/ChipGroup';
import { DatasetDownload } from './components/DatasetDownload';
import { PeriodFilter } from './components/PeriodFilter';
import { VariablePanel } from './components/VariablePanel';
import { COMPARE_TONES, MAX_COMPARED_NODES, toggleLimited } from './compare';
import { LIVE_PRESET, rangeFromPreset } from './period';
import './telemetry.css';

// Solo las variables que manda el nodo: `/telemetry/history` no grafica el pH, que se anota a
// mano y tiene su propia pantalla con su historial (Registro de pH). Pedirlo aquí daba 422.
const VARIABLE_OPTIONS = SENSOR_VARIABLES.map((variable) => ({
  value: variable.key,
  label: variable.shortLabel,
  icon: variable.icon,
}));

/** Abre con todas: cada variable en su propia fila, de arriba abajo. */
const ALL_VARIABLE_KEYS = VARIABLE_OPTIONS.map((option) => option.value);

/** Convierte las fechas del filtro (`AAAA-MM-DD`) en un rango de días completos. */
function rangeFromDates({ from, to }) {
  return {
    from: new Date(`${from}T00:00:00`).toISOString(),
    to: new Date(`${to}T23:59:59`).toISOString(),
  };
}

/**
 * Histórico (docs/diseno/pantallas.md, sección 3): arriba se elige el periodo, qué variables
 * ver (una gráfica por cada una, cada una en su fila) y qué nodos comparar (hasta 3, una línea
 * por nodo). Abre en «En vivo» con todas las variables del nodo elegido en la consola.
 */
export function HistoryPage() {
  const devices = useDevices();
  const nodes = devices.data ?? [];
  const { selectedNodeId, selectNode } = useConsole();
  const [variableKeys, setVariableKeys] = useState(ALL_VARIABLE_KEYS);
  const [chosenNodeIds, setChosenNodeIds] = useState(null);
  const [preset, setPreset] = useState(LIVE_PRESET);
  // El rango se fija al elegir el atajo y no en cada render, para no cambiar la clave de
  // la consulta (y volver a pedir los datos) cada vez que se pinta la pantalla.
  const [presetRange, setPresetRange] = useState(() => rangeFromPreset('24h'));
  const [customDates, setCustomDates] = useState({ from: '', to: '' });

  const known = new Set(nodes.map((node) => node.node_id));
  const fallbackNodeId = known.has(selectedNodeId) ? selectedNodeId : nodes[0]?.node_id;
  const chosen = (chosenNodeIds ?? []).filter((nodeId) => known.has(nodeId));
  const nodeIds = chosen.length > 0 ? chosen : fallbackNodeId ? [fallbackNodeId] : [];
  const nodeNames = Object.fromEntries(nodes.map((node) => [node.node_id, node.name]));
  const isLive = preset === LIVE_PRESET;
  const hasCustomDates = Boolean(customDates.from && customDates.to);
  const customError =
    hasCustomDates && customDates.from > customDates.to
      ? 'La fecha "desde" debe ser anterior a "hasta".'
      : undefined;
  const range =
    preset === 'custom'
      ? hasCustomDates && !customError
        ? rangeFromDates(customDates)
        : null
      : presetRange;

  function changePreset(value) {
    setPreset(value);
    if (value !== 'custom' && value !== LIVE_PRESET) setPresetRange(rangeFromPreset(value));
  }

  function toggleNode(nodeId) {
    const next = toggleLimited(nodeIds, nodeId, MAX_COMPARED_NODES);
    setChosenNodeIds(next);
    // El primer nodo es el de la consola: así la consola y el histórico miran lo mismo.
    selectNode(next[0], { focus: false });
  }

  return (
    <>
      <PageHeader
        eyebrow="Telemetría"
        title="Histórico"
        description="Cómo cambió cada variable del cultivo en el tiempo. Elija qué ver y qué nodos comparar."
      />

      <Card variant="soft" className="history-toolbar">
        <div className="field history-toolbar__group">
          <span className="field__label">Periodo</span>
          <PeriodFilter
            preset={preset}
            onPresetChange={changePreset}
            customDates={customDates}
            onCustomDatesChange={setCustomDates}
            error={customError}
          />
        </div>
        <ChipGroup
          className="history-toolbar__group history-toolbar__group--grow"
          label="Qué ver"
          options={VARIABLE_OPTIONS}
          selected={variableKeys}
          max={VARIABLE_OPTIONS.length}
          onToggle={(key) =>
            setVariableKeys(
              // Se conserva el orden de las fichas aunque se vuelvan a marcar en otro orden.
              ALL_VARIABLE_KEYS.filter((item) =>
                toggleLimited(variableKeys, key, VARIABLE_OPTIONS.length).includes(item),
              ),
            )
          }
        />
        {nodes.length > 1 && (
          <ChipGroup
            className="history-toolbar__group"
            label="Qué nodos comparar"
            hint={`(hasta ${MAX_COMPARED_NODES})`}
            options={nodes.map((node) => ({
              value: node.node_id,
              label: node.name,
              color: COMPARE_TONES[nodeIds.indexOf(node.node_id)],
            }))}
            selected={nodeIds}
            max={MAX_COMPARED_NODES}
            onToggle={toggleNode}
          />
        )}
        <DatasetDownload
          nodeId={nodeIds[0]}
          nodeName={nodeNames[nodeIds[0]]}
          range={range}
          isLive={isLive}
        />
        {isLive && nodeIds.length > 1 && (
          <p className="muted history-toolbar__note">
            En vivo se ve solo {nodeNames[nodeIds[0]]}. Para comparar los nodos elija 24 h, 7 días,
            30 días o fechas.
          </p>
        )}
      </Card>

      <QueryState
        query={devices}
        isEmpty={(list) => list.length === 0}
        emptyMessage="No hay nodos registrados todavía."
        emptyIcon="chip"
        skeleton={{ height: 320 }}
      >
        {() => (
          <div className="history-panels">
            {variableKeys.map((key) => (
              <VariablePanel
                key={key}
                variable={getVariable(key)}
                nodeIds={nodeIds}
                nodeNames={nodeNames}
                range={range}
                isLive={isLive}
              />
            ))}
          </div>
        )}
      </QueryState>
    </>
  );
}
