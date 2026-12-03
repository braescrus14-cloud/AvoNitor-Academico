import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { QueryState } from '@/components/ui/QueryState';
import { StatGrid } from '@/components/ui/StatGrid';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { formatDateTime, formatNumber } from '@/lib/format';

import { useWeatherForecast } from '../api';
import { hourlyBars } from '../weatherInputs';
import { WeatherBalanceChart } from './WeatherBalanceChart';

const HOUR_MS = 3_600_000;

/**
 * Lo que viene: las 24 horas de pronóstico con las que el riego decide en esta hora, con la
 * lluvia hacia arriba y la ET0 hacia abajo como en las últimas 72 h. Las sumas las da el core
 * (son las que recibe el modelo) y dice si el pronóstico todavía le sirve; aquí solo se pinta.
 */
export function WeatherForecast() {
  const { farm } = useCurrentFarm();
  const forecast = useWeatherForecast();

  return (
    <Card
      eyebrow={`Open-Meteo · ${farm?.name ?? 'Finca'}`}
      title="Pronóstico · próximas 24 h"
      className="weather-balance weather-forecast"
    >
      <QueryState query={forecast} skeleton={{ count: 2, height: 120 }}>
        {({ forecast: coming }) => {
          if (!coming) {
            return (
              <EmptyState
                icon="rain"
                message="La finca aún no tiene pronóstico. La tarea horaria lo trae en la próxima consulta."
              />
            );
          }
          const { window, current, hours } = coming;
          const marks = hours.map((item) => Date.parse(item.hour));
          const chart = hourlyBars(hours, {
            fromMs: Math.min(...marks) - HOUR_MS,
            toMs: Math.max(...marks),
          });
          return (
            <>
              <StatGrid
                items={[
                  {
                    label: 'Lluvia esperada',
                    value:
                      window.precipitation_mm === null
                        ? null
                        : formatNumber(window.precipitation_mm, 1),
                    unit: 'mm',
                    tone: 'humidity',
                    note: `suma de ${window.hours} horas, la que recibe el modelo`,
                  },
                  {
                    label: 'Probabilidad máxima',
                    value:
                      window.precipitation_probability_pct === null
                        ? null
                        : formatNumber(window.precipitation_probability_pct),
                    unit: '%',
                    tone: 'humidity',
                    note: 'la hora más probable de llover',
                  },
                  {
                    label: 'Emitido',
                    value: <TimeAgo value={window.issued_at} />,
                    note: formatDateTime(window.issued_at),
                  },
                ]}
              />
              <p className="weather-forecast__state">
                {current ? (
                  <StatusBadge tone="ok">El modelo de riego lo está usando</StatusBadge>
                ) : (
                  <StatusBadge tone="warning" icon="alert">
                    Vencido: el modelo decide sin clima
                  </StatusBadge>
                )}
                <span className="muted">
                  {current
                    ? 'Tiene menos de 3 h. El riego decide con este pronóstico hasta que llegue uno nuevo.'
                    : 'Tiene más de 3 h y el modelo ya no lo usa. Revise la conexión abajo.'}
                </span>
              </p>
              <WeatherBalanceChart {...chart} />
            </>
          );
        }}
      </QueryState>
    </Card>
  );
}
