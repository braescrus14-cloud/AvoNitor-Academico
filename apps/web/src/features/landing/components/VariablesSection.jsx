import { useState } from 'react';

import { seriesOf } from '@/lib/live';
import { HISTORY_VARIABLES } from '@/lib/variables';

import { useDemoVariableHistory } from '../demo';
import { Reveal } from './Reveal';
import { ShowcaseDeck } from './ShowcaseDeck';
import { VariableCard } from './VariableCard';
import { VariableStage } from './VariableStage';

/**
 * «Qué mide»: la lista cerrada de variables de `lib/variables.js` como una baraja. Cada
 * carta, en grande, muestra el dato en vivo del nodo elegido en la simulación, su día hora
 * por hora y dónde cayó dentro del rango del sensor; el pH se marca como registro manual.
 * El nodo elegido se mantiene al pasar de una carta a otra.
 *
 * @param {{ live: ReturnType<typeof import('../demo').useDemoLive> }} props
 */
export function VariablesSection({ live }) {
  const [chosenNodeId, setChosenNodeId] = useState(null);
  const fallback = live.devices.find((item) => item.online) ?? live.devices[0];
  const device = live.devices.find((item) => item.node_id === chosenNodeId) ?? fallback;
  const readings = device ? (live.readings[device.node_id] ?? []) : [];
  const latest = readings.at(-1) ?? device?.latest_reading;
  const history = useDemoVariableHistory(live.devices);
  const nodes = live.devices.map((item) => ({
    nodeId: item.node_id,
    name: item.name,
    online: item.online,
  }));

  const valueOf = (variable) => {
    if (!variable.manual) return latest?.[variable.key];
    const own = history[variable.key]?.nodes.find((node) => node.nodeId === device?.node_id);
    return own?.points.at(-1)?.avg;
  };
  const items = HISTORY_VARIABLES.map((variable) => ({ ...variable, value: valueOf(variable) }));

  return (
    <section id="que-mide" className="landing-section" aria-labelledby="variables-title">
      <Reveal className="landing-section__head">
        <span className="eyebrow">Qué mide</span>
        <h2 id="variables-title">Lo que necesita saber de cada lote, y nada más.</h2>
        <p className="landing-section__lead">
          Cada cifra de la plataforma sale de un sensor del nodo, del servicio de clima, del modelo
          de riego o de un registro suyo. Elija una variable para ver su día hora por hora, con las
          lecturas de la simulación.
        </p>
      </Reveal>
      <Reveal>
        <ShowcaseDeck
          label="Variables que mide AvoNitor"
          items={items}
          renderStage={(variable) => (
            <VariableStage
              variable={variable}
              value={variable.value}
              nodes={nodes}
              nodeId={device?.node_id}
              onNodeChange={setChosenNodeId}
              history={history[variable.key]}
            />
          )}
          renderCard={(variable) => (
            <VariableCard
              variable={variable}
              value={variable.value}
              series={seriesOf(readings, variable.key)}
              pulseKey={latest?.ts}
            />
          )}
        />
      </Reveal>
    </section>
  );
}
