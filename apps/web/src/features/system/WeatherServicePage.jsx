import { AnimatePresence, motion } from 'motion/react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { Icon } from '@/components/ui/Icon';
import { PageHeader } from '@/components/ui/PageHeader';
import { QueryState } from '@/components/ui/QueryState';
import { RadialGauge } from '@/components/ui/RadialGauge';
import { StatGrid } from '@/components/ui/StatGrid';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { useCurrentFarm } from '@/hooks/useCurrentFarm';
import { formatDateTime, formatNumber } from '@/lib/format';
import { errorReason } from '@/lib/api/client';

import { useCheckWeatherService, useWeatherService } from './api';
import { LatencyChart } from './components/LatencyChart';
import { WeatherBalance } from './components/WeatherBalance';
import { WeatherDelivery } from './components/WeatherDelivery';
import { WeatherForecast } from './components/WeatherForecast';
import { latencyStats } from './weatherChecks';
import './system.css';

/** Insignia del estado de la última consulta; `null` es que aún no hay ninguna. */
function ServiceStatus({ status }) {
  if (status === 'ok') {
    return (
      <StatusBadge tone="ok" pulse>
        Disponible
      </StatusBadge>
    );
  }
  if (status === 'error') {
    return (
      <StatusBadge tone="danger" icon="critical">
        Con fallas
      </StatusBadge>
    );
  }
  return <StatusBadge tone="off">Sin consultas todavía</StatusBadge>;
}

/**
 * Servicio climático. Primero el clima que trae para la finca que se ve: la lluvia y la ET0
 * de las últimas 72 h con las sumas que el modelo saca de ellas, y el pronóstico de las
 * próximas 24 h con el que decide el riego. Después la salud del
 * proveedor: cifras clave (éxito, latencia, fallas), su estado, el clima de hoy y la latencia
 * de sus últimas consultas, con su registro. Sin clima el modelo decide sin esas variables.
 * Antes de la primera consulta la API devuelve `status` y el porcentaje en `null`.
 */
export function WeatherServicePage() {
  const service = useWeatherService();
  const check = useCheckWeatherService();

  function runCheck() {
    check.mutate(undefined, {
      onSuccess: (data) =>
        toast.success('El servicio respondió', {
          description: `${data.provider} · ${data.checks[0].latency_ms} ms`,
        }),
      onError: (error) =>
        toast.error('El servicio no respondió', { description: errorReason(error) }),
    });
  }

  // Sin finca, la lluvia y el pronóstico no se piden (dependen de la finca) y sus tarjetas
  // se quedaban cargando para siempre.
  const { farm, isReady } = useCurrentFarm();
  const noFarm = isReady && !farm;

  return (
    <>
      <PageHeader
        eyebrow="Sistema"
        title="Servicio climático"
        description="La lluvia, la evapotranspiración (ET0) y el pronóstico de la finca llegan de Open-Meteo. Arriba, lo que trae; abajo, si responde bien."
      >
        <Button
          variant="secondary"
          icon="refresh"
          onClick={runCheck}
          disabled={check.isPending}
          className={check.isPending ? 'is-spinning' : undefined}
        >
          {check.isPending ? 'Consultando…' : 'Probar conexión'}
        </Button>
      </PageHeader>
      <QueryState query={service} skeleton={{ count: 2, height: 220 }}>
        {(data) => {
          const stats = latencyStats(data.checks);
          return (
            <div className="weather-service">
              {noFarm ? (
                <EmptyState
                  icon="rain"
                  message="Aún no hay fincas. Se dan de alta en Sistema › Fincas y nodos; la lluvia y el pronóstico llegan en la siguiente consulta horaria."
                />
              ) : (
                <>
                  <WeatherBalance />
                  <WeatherForecast />
                </>
              )}
              <StatGrid
                items={[
                  {
                    label: 'Éxito 24 h',
                    value:
                      data.success_rate_24h_pct === null
                        ? null
                        : formatNumber(data.success_rate_24h_pct),
                    unit: '%',
                    note: 'consultas que respondieron',
                  },
                  {
                    label: 'Latencia típica',
                    value: stats.medianMs,
                    unit: 'ms',
                    note: `mediana de las últimas ${data.checks.length} consultas`,
                  },
                  {
                    label: 'Fallas recientes',
                    value: data.checks.length === 0 ? null : stats.failures,
                    note: `de ${data.checks.length} consultas`,
                    tone: stats.failures > 0 ? 'temp' : undefined,
                  },
                ]}
              />
              <div className="system-layout">
                <Card eyebrow="Proveedor" title={data.provider} className="weather-status">
                  <div className="weather-status__body">
                    <RadialGauge
                      pct={data.success_rate_24h_pct}
                      tone="humidity"
                      size={112}
                      muted={data.success_rate_24h_pct === null}
                      label={
                        data.success_rate_24h_pct === null
                          ? 'Sin consultas en las últimas 24 h'
                          : `Consultas exitosas en 24 h: ${formatNumber(data.success_rate_24h_pct)} %`
                      }
                    >
                      <strong className="tabular">
                        {data.success_rate_24h_pct === null
                          ? '—'
                          : `${formatNumber(data.success_rate_24h_pct)}%`}
                      </strong>
                      <span className="muted">éxito 24 h</span>
                    </RadialGauge>
                    <div className="stack-sm">
                      <ServiceStatus status={data.status} />
                      <p>
                        Último dato válido
                        <br />
                        {data.last_success_at ? (
                          <>
                            <strong>
                              <TimeAgo value={data.last_success_at} />
                            </strong>
                            <span className="muted"> · {formatDateTime(data.last_success_at)}</span>
                          </>
                        ) : (
                          <strong>Ninguno todavía</strong>
                        )}
                      </p>
                      <p className="muted">
                        Variables: lluvia de las últimas 24 h y probabilidad de lluvia de las
                        próximas 12 h.
                      </p>
                    </div>
                  </div>
                </Card>
                {!noFarm && <WeatherDelivery />}
              </div>
              <Card eyebrow="Registro" title="Últimas consultas">
                {data.checks.length === 0 ? (
                  <EmptyState
                    icon="rain"
                    message="Aún no hay consultas. La tarea horaria hará la primera, o use «Probar conexión»."
                  />
                ) : (
                  <LatencyChart checks={data.checks} />
                )}
                <ul className="check-list">
                  <AnimatePresence initial={false}>
                    {data.checks.map((item, index) => (
                      <motion.li
                        key={`${item.at}-${index}`}
                        layout
                        initial={{ opacity: 0, y: -8 }}
                        animate={{ opacity: 1, y: 0 }}
                      >
                        <span className={`check-list__dot check-list__dot--${item.status}`}>
                          <Icon name={item.status === 'ok' ? 'check' : 'close'} size={14} />
                        </span>
                        <span>{formatDateTime(item.at)}</span>
                        <span className="muted tabular">
                          {item.status === 'ok' ? `${item.latency_ms} ms` : item.detail}
                        </span>
                      </motion.li>
                    ))}
                  </AnimatePresence>
                </ul>
              </Card>
            </div>
          );
        }}
      </QueryState>
    </>
  );
}
