import { Card } from '@/components/ui/Card';
import { KeyValueList } from '@/components/ui/KeyValueList';

/**
 * Catálogo de componentes del kit con sus especificaciones (señal, pin, rango, precisión),
 * tal como las da `GET /system/kit-catalog`.
 *
 * @param {{ catalog: {
 *   model: string, label: string, unit: string, max_per_node: number,
 *   specs: { label: string, value: string }[],
 * }[] }} props
 */
export function KitCatalog({ catalog }) {
  return (
    <div className="grid-cards">
      {catalog.map((component) => (
        <Card key={component.model} eyebrow={component.label} title={component.model}>
          <KeyValueList
            items={[
              { label: 'Mide', value: component.unit },
              {
                label: 'Por nodo',
                value: component.max_per_node > 1 ? `Hasta ${component.max_per_node}` : 'Uno',
              },
              ...component.specs,
            ]}
          />
        </Card>
      ))}
    </div>
  );
}
