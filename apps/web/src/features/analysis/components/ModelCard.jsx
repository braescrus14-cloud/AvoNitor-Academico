import { motion } from 'motion/react';

import { Card } from '@/components/ui/Card';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { USE_MOCKS } from '@/lib/api/client';
import { formatDateTime, formatNumber } from '@/lib/format';

import { describeModelFeatures } from '../modelFeatures';

const METRICS = [
  { key: 'accuracy', label: 'Exactitud' },
  { key: 'f1', label: 'F1' },
];

/**
 * Ficha del modelo de riego: qué algoritmo es, con qué variables decide y cómo le fue en la
 * validación frente a la meta. Las métricas las publica `ml/`; aquí solo se muestran.
 *
 * @param {{ model: object }} props Respuesta de `GET /analysis/model`.
 */
export function ModelCard({ model }) {
  const features = describeModelFeatures(model.features);
  return (
    <Card variant="hero" eyebrow="Modelo en uso" title={model.algorithm} className="model-card">
      <p className="muted">
        Versión {model.model_version} · entrenado el {formatDateTime(model.trained_at)} · se ejecuta
        cada {model.schedule_minutes} min
      </p>
      <div className="model-card__metrics">
        {METRICS.map((metric) => {
          const value = model.metrics[metric.key];
          const target = model.targets[metric.key];
          return (
            <div key={metric.key} className="model-metric">
              <span className="model-metric__label">{metric.label}</span>
              <strong className="tabular">{formatNumber(value * 100)} %</strong>
              <span className="model-metric__bar" aria-hidden="true">
                <motion.span
                  initial={{ width: 0 }}
                  animate={{ width: `${value * 100}%` }}
                  transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
                />
                <i style={{ left: `${target * 100}%` }} />
              </span>
              <StatusBadge tone={value >= target ? 'ok' : 'warning'} icon="target">
                Meta {formatNumber(target * 100)} %
              </StatusBadge>
            </div>
          );
        })}
      </div>
      <div className="model-card__features">
        <span className="eyebrow">Variables que usa</span>
        <ul>
          {features.labels.map((label) => (
            <li key={label}>{label}</li>
          ))}
        </ul>
        {features.derived > 0 && (
          <p className="muted">y {features.derived} variables calculadas a partir de ellas.</p>
        )}
      </div>
      {USE_MOCKS && <p className="muted">Modo demostración: las métricas son de ejemplo.</p>}
    </Card>
  );
}
