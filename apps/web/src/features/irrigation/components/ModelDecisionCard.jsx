import { Link } from 'react-router';

import { Card } from '@/components/ui/Card';
import { RecommendationStatus } from '@/components/ui/RecommendationStatus';
import { Switch } from '@/components/ui/Switch';
import { TimeAgo } from '@/components/ui/TimeAgo';

/**
 * Lo que decide el modelo para el nodo, en una sola tarjeta: si el sistema riega solo (modo
 * automático), qué recomendó la última vez y por qué. El motivo lo arma el core (`reason`);
 * aquí solo se muestra.
 *
 * @param {{
 *   automatic: boolean,
 *   onAutomaticChange: (enabled: boolean) => void,
 *   isSaving: boolean,
 *   recommendation?: { irrigation_recommended: boolean, created_at: string, reason: string | null },
 * }} props
 */
export function ModelDecisionCard({ automatic, onAutomaticChange, isSaving, recommendation }) {
  return (
    <Card
      variant="soft"
      eyebrow="Modelo de riego"
      title="Decisión del modelo"
      action={
        <Switch
          label="Modo automático"
          checked={automatic}
          onChange={onAutomaticChange}
          disabled={isSaving}
        />
      }
    >
      <p className="muted">
        {automatic
          ? 'Modo automático: el sistema riega solo cuando el modelo lo recomienda.'
          : 'Modo manual: el modelo solo recomienda; el riego lo enciende usted desde la app.'}
      </p>
      {recommendation ? (
        <div className="model-decision">
          <RecommendationStatus recommended={recommendation.irrigation_recommended} />
          {recommendation.reason && <p>{recommendation.reason}</p>}
          <p className="muted">
            Último análisis <TimeAgo value={recommendation.created_at} /> ·{' '}
            <Link to="/analisis">Ver análisis</Link>
          </p>
        </div>
      ) : (
        <p className="muted">El modelo aún no ha analizado este nodo.</p>
      )}
    </Card>
  );
}
