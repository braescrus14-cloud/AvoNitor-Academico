import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { KeyValueList } from '@/components/ui/KeyValueList';
import { QueryState } from '@/components/ui/QueryState';
import { useChangeSoilCalibration, useSoilCalibration } from '@/features/telemetry/api';
import { formatDateTime } from '@/lib/format';

/** De dónde salió la calibración, dicho para el agricultor. */
const SOURCE_TEXT = {
  firmware: 'La de fábrica. AvoNitor la ajustará solo cuando el suelo se moje.',
  auto: 'Ajustada por AvoNitor con las lecturas de este nodo.',
  manual: 'Ajustada a mano. AvoNitor no la cambia solo.',
};
// Más ADC es más seco; el ADC del ESP32 va de 0 a 4095. Seco y mojado separados por lo menos
// 500, como exige la API (`calibration.MIN_SPAN_ADC`).
const ADC_MAX = 4095;
const MIN_SPAN_ADC = 500;

/**
 * Cómo pasa el nodo la lectura de la sonda a porcentaje (ADR 0015) y, para un `admin`, cómo
 * corregirla o devolverla al ajuste automático. Al cambiarla se recalculan las lecturas.
 *
 * @param {{ nodeId: string, isAdmin: boolean }} props
 */
export function SoilCalibrationCard({ nodeId, isAdmin }) {
  const calibration = useSoilCalibration(nodeId);
  return (
    <section className="node-part" aria-labelledby="soil-calibration-title">
      <h2 id="soil-calibration-title" className="node-part__title">
        Ajuste de la sonda del suelo
      </h2>
      <p className="muted">
        La sonda mide un número entre 0 (muy mojado) y 4095 (seco o suelta). Con este ajuste se
        convierte en el porcentaje de humedad.
      </p>
      <QueryState query={calibration} skeleton={{ count: 1, height: 120 }}>
        {(data) => <CalibrationBody data={data} nodeId={nodeId} isAdmin={isAdmin} />}
      </QueryState>
    </section>
  );
}

function CalibrationBody({ data, nodeId, isAdmin }) {
  return (
    <>
      <p>{SOURCE_TEXT[data.source] ?? data.source}</p>
      <KeyValueList
        items={[
          { label: 'Sonda seca (0 %)', value: String(data.dry_adc) },
          { label: 'Sonda mojada (100 %)', value: String(data.wet_adc) },
          ...(data.updated_at
            ? [{ label: 'Último cambio', value: formatDateTime(data.updated_at) }]
            : []),
        ]}
      />
      {isAdmin && (
        <CalibrationEditor
          key={`${data.source}-${data.dry_adc}-${data.wet_adc}`}
          data={data}
          nodeId={nodeId}
        />
      )}
    </>
  );
}

function CalibrationEditor({ data, nodeId }) {
  const [dry, setDry] = useState(String(data.dry_adc));
  const [wet, setWet] = useState(String(data.wet_adc));
  const [confirming, setConfirming] = useState(false);
  const change = useChangeSoilCalibration(nodeId);
  const values = { dry_adc: Number(dry), wet_adc: Number(wet) };
  const inRange = (value) => Number.isInteger(value) && value >= 0 && value <= ADC_MAX;
  const error =
    !inRange(values.dry_adc) || !inRange(values.wet_adc)
      ? `Escriba números enteros entre 0 y ${ADC_MAX}.`
      : values.dry_adc - values.wet_adc < MIN_SPAN_ADC
        ? `La sonda seca debe marcar por lo menos ${MIN_SPAN_ADC} más que la mojada.`
        : null;
  const changed = values.dry_adc !== data.dry_adc || values.wet_adc !== data.wet_adc;

  // Guardar recalcula todo el historial del nodo: se pide confirmar antes (sin `confirm()`,
  // que bloquea la página).
  function submit(event) {
    event.preventDefault();
    if (error || !changed) return;
    if (!confirming) {
      setConfirming(true);
      return;
    }
    change.mutate(values);
  }

  return (
    <form className="stack" onSubmit={submit}>
      <div className="row">
        {[
          ['Sonda seca', dry, setDry],
          ['Sonda mojada', wet, setWet],
        ].map(([label, value, setValue]) => (
          <Field key={label} label={label}>
            {(props) => (
              <input
                {...props}
                className="input"
                inputMode="numeric"
                value={value}
                onChange={(event) => setValue(event.target.value)}
              />
            )}
          </Field>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      {change.isError && <p role="alert">{change.error.message}</p>}
      {confirming && !error && (
        <p className="muted">
          Se recalculará la humedad de todas las lecturas guardadas de este nodo y el ajuste
          automático dejará de cambiarlo. ¿Seguro?
        </p>
      )}
      <div className="row">
        <Button type="submit" disabled={Boolean(error) || !changed || change.isPending}>
          {change.isPending ? 'Guardando…' : confirming ? 'Sí, guardar ajuste' : 'Guardar ajuste'}
        </Button>
        <Button
          variant="ghost"
          disabled={change.isPending || data.source !== 'manual'}
          onClick={() => change.mutate(null)}
        >
          Volver al ajuste automático
        </Button>
      </div>
    </form>
  );
}
