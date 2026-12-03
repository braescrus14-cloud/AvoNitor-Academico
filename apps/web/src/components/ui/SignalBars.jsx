/**
 * Niveles habituales de RSSI para Wi-Fi de 2,4 GHz, en dBm. Solo deciden cuántas barras se
 * dibujan; el número siempre se muestra al lado.
 */
const RSSI_LEVELS = [
  { min: -60, bars: 4, label: 'Excelente' },
  { min: -70, bars: 3, label: 'Buena' },
  { min: -80, bars: 2, label: 'Regular' },
  { min: -Infinity, bars: 1, label: 'Débil' },
];
const BAR_COUNT = 4;

/**
 * Intensidad de la señal Wi-Fi del nodo como barras de celular, con los dBm y una palabra.
 *
 * @param {{ rssi: number | null | undefined, muted?: boolean }} props `rssi_dbm` de la API;
 *   `muted` para un nodo desconectado (es la última señal conocida).
 */
export function SignalBars({ rssi, muted = false }) {
  if (typeof rssi !== 'number') return <span className="muted">Sin dato</span>;
  const level = RSSI_LEVELS.find((item) => rssi >= item.min);

  return (
    <span className={muted ? 'signal signal--muted' : `signal signal--${level.bars}`}>
      <span className="signal__bars" aria-hidden="true">
        {Array.from({ length: BAR_COUNT }, (_, index) => (
          <i key={index} className={index < level.bars ? 'is-on' : undefined} />
        ))}
      </span>
      <span className="tabular">{rssi} dBm</span>
      <span className="signal__label">· {level.label}</span>
    </span>
  );
}
