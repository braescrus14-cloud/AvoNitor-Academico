import { Field } from '@/components/ui/Field';
import { SegmentedControl } from '@/components/ui/SegmentedControl';

import { PERIOD_PRESETS } from '../period';

/**
 * Selector de periodo: atajos o un par de fechas "desde / hasta".
 *
 * @param {{
 *   preset: string,
 *   onPresetChange: (value: string) => void,
 *   customDates: { from: string, to: string },
 *   onCustomDatesChange: (dates: { from: string, to: string }) => void,
 *   error?: string,
 * }} props `customDates` en formato `AAAA-MM-DD`.
 */
export function PeriodFilter({ preset, onPresetChange, customDates, onCustomDatesChange, error }) {
  return (
    <div className="stack">
      <SegmentedControl
        label="Periodo"
        options={PERIOD_PRESETS}
        value={preset}
        onChange={onPresetChange}
      />
      {preset === 'custom' && (
        <div className="date-range">
          <Field label="Desde" error={error}>
            {(controlProps) => (
              <input
                {...controlProps}
                className="input"
                type="date"
                value={customDates.from}
                onChange={(event) =>
                  onCustomDatesChange({ ...customDates, from: event.target.value })
                }
              />
            )}
          </Field>
          <Field label="Hasta">
            {(controlProps) => (
              <input
                {...controlProps}
                className="input"
                type="date"
                value={customDates.to}
                onChange={(event) =>
                  onCustomDatesChange({ ...customDates, to: event.target.value })
                }
              />
            )}
          </Field>
        </div>
      )}
    </div>
  );
}
