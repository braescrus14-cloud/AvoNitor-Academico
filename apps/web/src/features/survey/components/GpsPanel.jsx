import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { formatNumber } from '@/lib/format';

import { FAIR_ACCURACY_M, accuracyLevel } from '../capture';

const LEVELS = {
  good: { tone: 'ok', label: 'Precisión buena' },
  fair: { tone: 'warning', label: 'Precisión regular' },
  poor: { tone: 'danger', label: 'Señal débil' },
  none: { tone: 'info', label: 'Sin precisión' },
};

const MESSAGES = {
  waiting: 'Buscando señal… A cielo abierto tarda menos.',
  denied:
    'El navegador no tiene permiso de ubicación. Actívelo en el candado de la barra de direcciones y recargue.',
  unavailable: 'El celular no da la ubicación ahora. Revise que el GPS esté encendido.',
  insecure: 'La ubicación solo funciona con HTTPS. Abra AvoNitor desde su dirección segura.',
  unsupported: 'Este navegador no da la ubicación. Escriba las coordenadas a mano.',
};

/**
 * Estado del GPS y el botón para marcar un punto. El punto es el promedio de las lecturas de
 * los últimos segundos: conviene quedarse quieto un momento antes de marcar. Con la señal
 * débil pide confirmar antes de marcar (ADR 0012).
 *
 * @param {{
 *   status: import('../useGeolocation').GpsStatus,
 *   average: import('../capture').Sample | null,
 *   sampleCount: number,
 *   onStart: () => void,
 *   onMark: () => void,
 *   disabled?: boolean,
 * }} props
 */
export function GpsPanel({ status, average, sampleCount, onStart, onMark, disabled }) {
  const [confirming, setConfirming] = useState(false);
  if (status === 'off') {
    return (
      <div className="gps-panel">
        <p className="muted">
          La ubicación se usa solo en esta pantalla y solo se guarda lo que usted marque.
        </p>
        <Button icon="crosshair" onClick={onStart} block>
          Encender GPS
        </Button>
      </div>
    );
  }
  if (status !== 'ok' || !average) {
    return (
      <div className="gps-panel" role="status">
        <p className="muted">{MESSAGES[status] ?? MESSAGES.waiting}</p>
      </div>
    );
  }
  const levelKey = accuracyLevel(average.accuracy_m);
  const level = LEVELS[levelKey];
  // Si la señal mejora mientras se confirma, ya no hace falta preguntar.
  const asking = confirming && levelKey === 'poor';

  function mark() {
    if (levelKey === 'poor' && !asking) {
      setConfirming(true);
      return;
    }
    setConfirming(false);
    onMark();
  }

  return (
    <div className="gps-panel" role="status">
      <div className="gps-panel__reading">
        <strong className="gps-panel__accuracy">± {formatNumber(average.accuracy_m)} m</strong>
        <StatusBadge tone={level.tone}>{level.label}</StatusBadge>
      </div>
      <p className="muted">
        Promedio de {sampleCount} {sampleCount === 1 ? 'lectura' : 'lecturas'} de los últimos 10 s.
      </p>
      {asking && (
        <p className="gps-panel__warning">
          La precisión es peor que {FAIR_ACCURACY_M} m: el punto puede caer fuera de donde está.
          Espere quieto unos segundos o márquelo igual.
        </p>
      )}
      <Button
        icon="target"
        size="lg"
        variant={asking ? 'danger' : 'primary'}
        block
        onClick={mark}
        disabled={disabled}
      >
        {asking ? 'Marcar igual' : 'Marcar punto'}
      </Button>
    </div>
  );
}
