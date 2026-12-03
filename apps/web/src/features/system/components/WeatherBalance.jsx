import { Card } from '@/components/ui/Card';
import { QueryState } from '@/components/ui/QueryState';
import { StatGrid } from '@/components/ui/StatGrid';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { useNow } from '@/hooks/useNow';
import { formatNumber } from '@/lib/format';

import { useWeatherHours } from '../api';
import { INPUT_WINDOW_H, hourlyBars, inputWindow, weatherInputs } from '../weatherInputs';
import { WeatherBalanceChart } from './WeatherBalanceChart';

const mm = (value, decimals = 1) => (value === null ? null : formatNumber(value, decimals));

/**
 * Las horas de lluvia y ET0 de Open-Meteo que el core le pasa al modelo de riego, de las
 * últimas 72 h, con las sumas que el modelo saca de ellas (lluvia de 72 h, ET0 de 24 h,
 * balance y horas sin lluvia). El pronóstico de 24 h va aparte y no está aquí. Solo muestra:
 * la decisión la toman el modelo y las reglas del core.
 */
export function WeatherBalance() {
  const { farm } = useCurrentFarm();
  // Termina en la última hora en punto: cambia una vez por hora y con ella la consulta.
  const range = inputWindow(useNow(60_000));
  const hours = useWeatherHours(range.fromMs, range.toMs);

  return (
    <Card
      eyebrow={`Open-Meteo · ${farm?.name ?? 'Finca'}`}
      title={`Lluvia y evapotranspiración · últimas ${INPUT_WINDOW_H} h`}
      className="weather-balance"
    >
      <QueryState query={hours} skeleton={{ count: 2, height: 120 }}>
        {(data) => {
          const inputs = weatherInputs(data.hours, range.toMs);
          const chart = hourlyBars(data.hours, range);
          const deficit = inputs.balance72 !== null && inputs.balance72 < 0;
          return (
            <>
              <StatGrid
                items={[
                  {
                    label: 'Lluvia 72 h',
                    value: mm(inputs.rain72),
                    unit: 'mm',
                    tone: 'humidity',
                    note: `${mm(inputs.rain24) ?? '—'} mm en las últimas 24 h`,
                  },
                  {
                    label: 'ET0 24 h',
                    value: mm(inputs.et024),
                    unit: 'mm',
                    tone: 'temp',
                    note: 'agua que el aire le quita al suelo',
                  },
                  {
                    label: 'Balance 72 h',
                    value: mm(inputs.balance72),
                    unit: 'mm',
                    tone: deficit ? 'temp' : 'soil',
                    note: deficit
                      ? 'se fue más agua de la que llovió'
                      : 'llovió más de lo que se fue',
                  },
                  {
                    label: 'Horas sin lluvia',
                    value:
                      inputs.hoursSinceRain === null ? `+${INPUT_WINDOW_H}` : inputs.hoursSinceRain,
                    unit: 'h',
                    note: 'desde la última hora con 1 mm o más',
                  },
                ]}
              />
              <WeatherBalanceChart {...chart} />
              <p className="muted weather-balance__note">
                Son las horas que recibe el modelo de riego; las sumas son las mismas que él saca de
                ellas. {inputs.hoursStored} de {INPUT_WINDOW_H} horas guardadas: una hora que falta
                no cuenta.
              </p>
            </>
          );
        }}
      </QueryState>
    </Card>
  );
}
