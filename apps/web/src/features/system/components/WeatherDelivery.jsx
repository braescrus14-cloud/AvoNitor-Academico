import { Card } from '@/components/ui/Card';
import { QueryState } from '@/components/ui/QueryState';
import { StatGrid } from '@/components/ui/StatGrid';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useWeatherToday } from '@/hooks/useWeatherToday';
import { formatNumber } from '@/lib/format';

/**
 * El clima de hoy de la finca que se ve (`GET /weather/today`): la lluvia de las últimas 24 h
 * y la probabilidad de las próximas 12 h, con la antigüedad de la consulta de la que salen.
 * No es lo que recibe el modelo: ese usa el pronóstico de 24 h y lo descarta a las 3 h.
 */
export function WeatherDelivery() {
  const { farm } = useCurrentFarm();
  const today = useWeatherToday();
  return (
    <Card eyebrow={farm?.name ?? 'Finca'} title="Clima de la finca">
      <QueryState query={today} skeleton={{ count: 1, height: 120 }}>
        {(data) => (
          <>
            <StatGrid
              items={[
                {
                  label: 'Lluvia 24 h',
                  value:
                    data.precipitation_mm === null ? null : formatNumber(data.precipitation_mm, 1),
                  unit: 'mm',
                  tone: 'humidity',
                },
                {
                  label: 'Probabilidad 12 h',
                  value:
                    data.precipitation_probability_pct === null
                      ? null
                      : formatNumber(data.precipitation_probability_pct),
                  unit: '%',
                  tone: 'soil',
                },
              ]}
            />
            <p className="muted weather-delivery__note">
              Consultado <TimeAgo value={data.fetched_at} /> en {data.source}. El modelo usa el
              pronóstico de 24 h; si el servicio falla por más de 3 h, decide sin datos del clima.
            </p>
          </>
        )}
      </QueryState>
    </Card>
  );
}
