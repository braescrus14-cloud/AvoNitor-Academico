import { Field } from './Field';
import { SegmentedControl } from './SegmentedControl';

/** Con pocos nodos caben como chips (un toque); con más, una lista desplegable. */
const MAX_NODES_AS_CHIPS = 4;

/**
 * Selector de nodo para las pantallas que trabajan sobre uno solo (histórico, riego, pH).
 *
 * @param {{
 *   nodes: { node_id: string, name: string, lot: string, online?: boolean }[],
 *   value: string,
 *   onChange: (nodeId: string) => void,
 *   label?: string,
 * }} props
 */
export function NodeSelect({ nodes, value, onChange, label = 'Nodo' }) {
  if (nodes.length <= MAX_NODES_AS_CHIPS) {
    return (
      <div className="field">
        <span className="field__label">{label}</span>
        <SegmentedControl
          label={label}
          value={value}
          onChange={onChange}
          options={nodes.map((node) => ({
            value: node.node_id,
            label: `${node.name} · ${node.lot}`,
            icon: node.online === false ? 'wifiOff' : 'sprout',
          }))}
        />
      </div>
    );
  }

  return (
    <Field label={label}>
      {(controlProps) => (
        <select
          {...controlProps}
          className="input"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        >
          {nodes.map((node) => (
            <option key={node.node_id} value={node.node_id}>
              {node.name} · {node.lot}
            </option>
          ))}
        </select>
      )}
    </Field>
  );
}
