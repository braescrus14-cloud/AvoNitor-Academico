import { Button } from '@/components/ui/Button';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { QUALITY_CHECKS, anomalyEvidence } from '@/lib/alerts';
import { formatDateTime } from '@/lib/format';

/**
 * Lo que dice una alerta del modelo (`kind = anomaly`, ADR 0013), en palabras de la finca: qué
 * notó la revisión automática, en qué números se basó y la pregunta «¿Acertó este aviso?». La
 * respuesta es la etiqueta real con que se mide el detector; se puede cambiar. La versión del
 * detector queda al pie, para quien la necesite.
 *
 * @param {{
 *   alert: object,
 *   isSaving: boolean,
 *   onAnswer: (correct: boolean) => void,
 * }} props `alert` es un elemento de `GET /alerts`.
 */
export function AlertFeedback({ alert, isSaving, onAnswer }) {
  const answered = alert.feedback !== null && alert.feedback !== undefined;
  return (
    <section className="alert-model" aria-label="Revisión automática">
      <p className="alert-model__source">
        AvoNitor revisa solo las lecturas del nodo para avisar cuando un sensor parece fallar. Si la
        sonda del suelo parece fallar, el riego automático deja de regar solo en ese nodo hasta que
        se arregle; el riego desde la app sigue disponible.
      </p>
      <KeyValueList
        items={[
          { label: 'Qué notó', value: QUALITY_CHECKS[alert.check_key] ?? alert.check_key },
          ...anomalyEvidence(alert.evidence),
        ]}
      />
      <div className="alert-model__question">
        <p>
          <strong>¿Acertó este aviso?</strong>{' '}
          {answered ? (
            <StatusBadge tone={alert.feedback ? 'ok' : 'off'}>
              {alert.feedback ? 'Sí' : 'No'} · {formatDateTime(alert.feedback_at)}
            </StatusBadge>
          ) : (
            <span className="muted">
              Si regaron a mano o fue algo que ustedes hicieron, responda «No». Su respuesta ayuda a
              que los avisos sean más precisos.
            </span>
          )}
        </p>
        <div className="alert-model__answers">
          <Button
            variant={alert.feedback === true ? 'primary' : 'secondary'}
            icon="check"
            aria-pressed={alert.feedback === true}
            disabled={isSaving}
            onClick={() => onAnswer(true)}
          >
            Sí, había un problema
          </Button>
          <Button
            variant={alert.feedback === false ? 'primary' : 'secondary'}
            icon="close"
            aria-pressed={alert.feedback === false}
            disabled={isSaving}
            onClick={() => onAnswer(false)}
          >
            No, todo estaba bien
          </Button>
        </div>
      </div>
      <p className="alert-model__version muted">Versión de la revisión: {alert.model_version}</p>
    </section>
  );
}
