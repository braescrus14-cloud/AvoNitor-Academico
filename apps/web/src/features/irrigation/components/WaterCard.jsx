import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Card } from '@/components/ui/Card';
import { Icon } from '@/components/ui/Icon';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { formatNumber } from '@/lib/format';

const formatLiters = (value) => formatNumber(value, 1);

/**
 * Agua aplicada hoy en el nodo, medida por el caudalímetro. Mientras el sensor no esté
 * instalado, el valor es de ejemplo y la tarjeta lo dice.
 *
 * @param {{ litersToday: number }} props `water_today_l` de la API.
 */
export function WaterCard({ litersToday }) {
  return (
    <Card
      eyebrow="Consumo de agua"
      title="Agua aplicada hoy"
      action={
        <StatusBadge tone="info" icon="clock">
          Caudalímetro de ejemplo
        </StatusBadge>
      }
    >
      <p className="water-total">
        <Icon name="waves" size={28} />
        <AnimatedNumber value={litersToday} format={formatLiters} />
        <span>litros</span>
      </p>
      <p className="muted">
        Se suma al terminar cada riego; el historial muestra los litros de cada uno.
      </p>
    </Card>
  );
}
