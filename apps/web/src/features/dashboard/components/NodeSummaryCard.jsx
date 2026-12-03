import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { Card } from '@/components/ui/Card';
import { Metric } from '@/components/ui/Metric';
import { RadialGauge } from '@/components/ui/RadialGauge';
import { Sparkline } from '@/components/ui/Sparkline';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { TimeAgo } from '@/components/ui/TimeAgo';
import { TrendDelta } from '@/components/ui/TrendDelta';
import { useRecentReadings } from '@/hooks/useRecentReadings';
import { formatDateTime, formatNumber } from '@/lib/format';
import { seriesOf, trendOf } from '@/lib/live';
import { toScalePct } from '@/lib/scale';
import { SENSOR_VARIABLES } from '@/lib/variables';

const [SOIL, ...AIR_VARIABLES] = SENSOR_VARIABLES;
const formatSoil = (value) => formatNumber(value, SOIL.decimals);
/** La humedad del suelo cambia despacio: su gráfica mira una ventana más larga. */
const SOIL_READINGS = 72;

/**
 * Estado actual de un nodo, en vivo. La humedad del suelo, que es la que decide el riego, va
 * en un medidor grande con su gráfica de las últimas lecturas; las otras tres variables, en
 * datos compactos con su propia mini gráfica y tendencia. Si el nodo está desconectado o la
 * lectura es antigua, todo se atenúa y se dice desde cuándo.
 *
 * @param {{ device: object }} props Elemento de `GET /devices`.
 */
export function NodeSummaryCard({ device }) {
  const reading = device.latest_reading;
  const isOld = !device.online || reading?.stale;
  const soil = reading?.[SOIL.key];
  const recent = useRecentReadings(device.node_id, { limit: SOIL_READINGS }).data?.readings;
  const lastRecent = recent?.at(-1);

  return (
    <Card
      as="article"
      eyebrow={device.lot}
      title={device.name}
      className={device.valve_open ? 'node-card node-card--irrigating' : 'node-card'}
      action={
        device.online ? (
          <StatusBadge tone="ok" pulse>
            En línea
          </StatusBadge>
        ) : (
          <StatusBadge tone="off" icon="wifiOff">
            Desconectado
          </StatusBadge>
        )
      }
    >
      {reading ? (
        <>
          <div className="node-card__soil">
            <RadialGauge
              pct={toScalePct(soil, SOIL.range)}
              tone={SOIL.tone}
              muted={isOld}
              label={`${SOIL.label}: ${formatSoil(soil) ?? 'sin dato'} ${SOIL.unit}`}
            >
              {typeof soil === 'number' ? (
                <span className="node-card__soil-value">
                  <AnimatedNumber value={soil} format={formatSoil} />
                  <small>{SOIL.unit}</small>
                </span>
              ) : (
                <span className="muted">Sin dato</span>
              )}
              <span className="node-card__soil-label">Suelo</span>
            </RadialGauge>
            <div className="node-card__soil-chart">
              <span className="node-card__chart-title">
                {SOIL.label}
                {!isOld && recent && (
                  <TrendDelta
                    trend={trendOf(recent, SOIL.key)}
                    decimals={SOIL.decimals}
                    unit={SOIL.unit}
                  />
                )}
              </span>
              <Sparkline
                values={seriesOf(recent, SOIL.key, SOIL_READINGS)}
                tone={SOIL.tone}
                muted={isOld}
                height={64}
                pulseKey={lastRecent?.ts}
                label={`${SOIL.label}: últimas lecturas del ${device.name}`}
              />
            </div>
          </div>
          <div className="node-card__air">
            {AIR_VARIABLES.map((variable) => (
              <Metric
                key={variable.key}
                variable={variable}
                value={reading[variable.key]}
                muted={isOld}
                compact
                series={seriesOf(recent, variable.key)}
                trend={recent && trendOf(recent, variable.key)}
                pulseKey={lastRecent?.ts}
              />
            ))}
          </div>
          <footer className="node-card__footer">
            {device.valve_open ? (
              <StatusBadge tone="info" icon="drop" pulse>
                Regando
              </StatusBadge>
            ) : (
              <StatusBadge tone="off" icon="valve">
                Válvula cerrada
              </StatusBadge>
            )}
            {isOld ? (
              <StatusBadge tone="warning" icon="alert">
                Lectura antigua · {formatDateTime(reading.ts)}
              </StatusBadge>
            ) : (
              <span className="node-card__seen muted">
                {lastRecent && <span className="tabular">Lectura #{lastRecent.seq} · </span>}
                <TimeAgo value={reading.ts} />
              </span>
            )}
          </footer>
          {device.valve_open && <span className="node-card__water" aria-hidden="true" />}
        </>
      ) : (
        <p className="muted">Este nodo todavía no ha enviado lecturas.</p>
      )}
    </Card>
  );
}
