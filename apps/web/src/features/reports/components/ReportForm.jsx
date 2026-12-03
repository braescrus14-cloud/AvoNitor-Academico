import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Field } from '@/components/ui/Field';
import { Icon } from '@/components/ui/Icon';
import { SegmentedControl } from '@/components/ui/SegmentedControl';

const DAY_MS = 24 * 3_600_000;
const PERIODS = [
  { value: '7', label: 'Últimos 7 días' },
  { value: '30', label: 'Últimos 30 días' },
  { value: '90', label: 'Últimos 90 días' },
];

/**
 * Formulario para generar un reporte: nombre, periodo y nodos incluidos. El resumen lo
 * calcula el core; la web solo envía qué se quiere.
 *
 * @param {{
 *   nodes: { node_id: string, name: string, lot: string }[],
 *   onCreate: (report: { title: string, from: string, to: string, node_ids: string[] }) => void,
 *   isPending: boolean,
 * }} props
 */
export function ReportForm({ nodes, onCreate, isPending }) {
  const [title, setTitle] = useState('');
  const [days, setDays] = useState(PERIODS[0].value);
  const [selected, setSelected] = useState(() => nodes.map((node) => node.node_id));

  function toggle(nodeId) {
    setSelected((current) =>
      current.includes(nodeId) ? current.filter((id) => id !== nodeId) : [...current, nodeId],
    );
  }

  function handleSubmit(event) {
    event.preventDefault();
    const to = new Date();
    const from = new Date(to.getTime() - Number(days) * DAY_MS);
    const period = PERIODS.find((item) => item.value === days).label.toLowerCase();
    onCreate({
      title: title.trim() || `Reporte · ${period}`,
      from: from.toISOString(),
      to: to.toISOString(),
      node_ids: selected,
    });
  }

  return (
    <Card eyebrow="Nuevo reporte" title="Generar reporte">
      <form className="stack" onSubmit={handleSubmit}>
        <Field label="Nombre (opcional)">
          {(controlProps) => (
            <input
              {...controlProps}
              className="input"
              maxLength={80}
              placeholder="Ej.: Semana 41 · Finca UTS"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
            />
          )}
        </Field>
        <div className="field">
          <span className="field__label">Periodo</span>
          <SegmentedControl label="Periodo" options={PERIODS} value={days} onChange={setDays} />
        </div>
        <fieldset className="field node-picker">
          <legend className="field__label">Nodos incluidos</legend>
          {nodes.map((node) => {
            const checked = selected.includes(node.node_id);
            return (
              <button
                key={node.node_id}
                type="button"
                role="checkbox"
                aria-checked={checked}
                className="node-picker__option"
                onClick={() => toggle(node.node_id)}
              >
                <span className="node-picker__box">
                  {checked && <Icon name="check" size={16} />}
                </span>
                {node.name} · {node.lot}
              </button>
            );
          })}
        </fieldset>
        <Button
          type="submit"
          size="lg"
          icon="filePlus"
          block
          disabled={isPending || selected.length === 0}
        >
          {isPending ? 'Generando…' : 'Generar reporte'}
        </Button>
        {selected.length === 0 && <p className="field__error">Elija al menos un nodo.</p>}
      </form>
    </Card>
  );
}
