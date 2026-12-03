import { Icon } from '@/components/ui/Icon';
import { Tabs } from '@/components/ui/Tabs';
import { KIND_DISPLAY, SEVERITY_DISPLAY } from '@/lib/alerts';

/**
 * Barra de filtros de la bandeja: estado (pestañas con su cuenta), severidad (varias a la
 * vez), nodo, tipo y búsqueda por texto.
 *
 * @param {{
 *   views: { value: string, label: string, count?: number }[],
 *   filters: { view: string, severities: string[], nodeId: string, kind: string, query: string },
 *   nodeIds: string[],
 *   onChange: (changes: object) => void,
 * }} props
 */
export function AlertFilters({ views, filters, nodeIds, onChange }) {
  function toggleSeverity(severity) {
    const severities = filters.severities.includes(severity)
      ? filters.severities.filter((item) => item !== severity)
      : [...filters.severities, severity];
    onChange({ severities });
  }

  return (
    <div className="alert-filters">
      <Tabs
        label="Estado de las alertas"
        tabs={views}
        value={filters.view}
        onChange={(view) => onChange({ view })}
      />
      <div className="alert-filters__row">
        <div className="alert-filters__chips" role="group" aria-label="Severidad">
          {Object.entries(SEVERITY_DISPLAY).map(([key, item]) => (
            <button
              key={key}
              type="button"
              className={`alert-chip alert-chip--${item.tone}`}
              aria-pressed={filters.severities.includes(key)}
              onClick={() => toggleSeverity(key)}
            >
              <Icon name={item.icon} size={14} /> {item.label}
            </button>
          ))}
        </div>
        <label className="alert-filters__field">
          <span className="visually-hidden">Nodo</span>
          <select
            className="input"
            value={filters.nodeId}
            onChange={(event) => onChange({ nodeId: event.target.value })}
          >
            <option value="">Nodo: todos</option>
            {nodeIds.map((nodeId) => (
              <option key={nodeId} value={nodeId}>
                {nodeId}
              </option>
            ))}
          </select>
        </label>
        <label className="alert-filters__field">
          <span className="visually-hidden">Tipo</span>
          <select
            className="input"
            value={filters.kind}
            onChange={(event) => onChange({ kind: event.target.value })}
          >
            <option value="">Tipo: todos</option>
            {Object.entries(KIND_DISPLAY).map(([key, item]) => (
              <option key={key} value={key}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label className="alert-filters__field alert-filters__search">
          <span className="visually-hidden">Buscar</span>
          <Icon name="scanEye" size={16} />
          <input
            className="input"
            type="search"
            placeholder="Buscar en las alertas"
            value={filters.query}
            onChange={(event) => onChange({ query: event.target.value })}
          />
        </label>
      </div>
    </div>
  );
}
