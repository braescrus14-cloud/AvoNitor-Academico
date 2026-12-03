import { AnimatePresence, motion } from 'motion/react';
import { useState } from 'react';

import { Button } from '@/components/ui/Button';
import { SegmentedControl } from '@/components/ui/SegmentedControl';
import { Icon } from '@/components/ui/Icon';
import { formatNumber, formatTime } from '@/lib/format';

import { DurationStepper } from './DurationStepper';

/** Duraciones más usadas, en minutos. El paso de +/− permite cualquier otra. */
const DURATION_PRESETS_MIN = [5, 10, 15, 30];
const DEFAULT_MINUTES = DURATION_PRESETS_MIN[0];

/**
 * Encendido manual, dentro de la tarjeta de la válvula cuando está cerrada. Nunca hay riego
 * sin duración: se elige primero y se confirma viendo a qué hora se apagará sola (salvaguarda
 * de AGENTS.md; el nodo la cumple de todos modos).
 *
 * Si el core dice que la lluvia vetaría el riego automático (`rain_blocks_irrigation`,
 * DEC-004), la confirmación lo avisa, pero no lo impide: con riego manual decide la persona.
 *
 * @param {{
 *   maxDurationS: number,
 *   disabled: boolean,
 *   onStart: (durationS: number) => void,
 *   isPending: boolean,
 *   rain?: { probabilityPct: number | null, blocks: boolean },
 * }} props `maxDurationS` y `rain` llegan de la API (`GET /irrigation/nodes/{id}`).
 */
export function ManualStart({ maxDurationS, disabled, onStart, isPending, rain }) {
  const maxMinutes = Math.floor(maxDurationS / 60);
  const [minutes, setMinutes] = useState(DEFAULT_MINUTES);
  // Hora prevista de apagado; existe solo mientras se pide confirmación.
  const [confirmEndsAt, setConfirmEndsAt] = useState(null);

  const presetOptions = DURATION_PRESETS_MIN.filter((preset) => preset <= maxMinutes).map(
    (preset) => ({ value: String(preset), label: `${preset} min` }),
  );

  function changeMinutes(value) {
    setMinutes(value);
    setConfirmEndsAt(null);
  }

  function confirm() {
    onStart(minutes * 60);
    setConfirmEndsAt(null);
  }

  return (
    <div className="manual-start">
      <p className="manual-start__label">Abrir la válvula ahora</p>
      <SegmentedControl
        label="Duración rápida"
        options={presetOptions}
        value={String(minutes)}
        onChange={(value) => changeMinutes(Number(value))}
      />
      <DurationStepper minutes={minutes} maxMinutes={maxMinutes} onChange={changeMinutes} />

      <AnimatePresence mode="wait" initial={false}>
        {confirmEndsAt ? (
          <motion.div
            key="confirm"
            className="confirm-box"
            role="alertdialog"
            aria-label="Confirmar riego"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.2 }}
          >
            <p>
              Se abrirá la válvula <strong>{minutes} min</strong> y se apagará sola a las{' '}
              <strong>{formatTime(confirmEndsAt)}</strong>.
            </p>
            {rain?.blocks && (
              <p className="confirm-box__warning">
                <Icon name="rain" size={18} />
                <span>
                  Probabilidad de lluvia de {formatNumber(rain.probabilityPct)} % en las próximas 24
                  h: el modo automático no regaría ahora. Puede regar igual si lo necesita.
                </span>
              </p>
            )}
            <div className="confirm-box__actions">
              <Button icon="drop" onClick={confirm} disabled={disabled || isPending}>
                Confirmar riego
              </Button>
              <Button variant="ghost" onClick={() => setConfirmEndsAt(null)}>
                Cancelar
              </Button>
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="start"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.2 }}
          >
            <Button
              icon="drop"
              size="lg"
              block
              disabled={disabled || isPending}
              onClick={() =>
                setConfirmEndsAt(new Date(Date.now() + minutes * 60_000).toISOString())
              }
            >
              {isPending ? 'Enviando orden…' : `Regar ${minutes} min`}
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
