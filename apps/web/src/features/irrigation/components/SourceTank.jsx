/**
 * La fuente de agua dibujada como un tanque con su nivel. La altura del agua es
 * `available_pct` de la API; sin capacidad conocida el tanque queda vacío y lo dice el texto.
 *
 * @param {{ pct: number | null, label: string }} props `label` es el nombre accesible.
 */
export function SourceTank({ pct, label }) {
  const level = Math.max(0, Math.min(100, pct ?? 0));
  return (
    <svg className="source-tank" viewBox="0 0 80 110" role="img" aria-label={label}>
      <defs>
        <clipPath id="source-tank-body">
          <rect x="8" y="10" width="64" height="92" rx="10" />
        </clipPath>
      </defs>
      <rect className="source-tank__body" x="8" y="10" width="64" height="92" rx="10" />
      <g clipPath="url(#source-tank-body)">
        <rect
          className="source-tank__water"
          x="8"
          width="64"
          y={10 + 92 * (1 - level / 100)}
          height={92 * (level / 100)}
        />
      </g>
      {[25, 50, 75].map((mark) => (
        <line
          key={mark}
          className="source-tank__mark"
          x1="60"
          x2="72"
          y1={10 + 92 * (1 - mark / 100)}
          y2={10 + 92 * (1 - mark / 100)}
        />
      ))}
      <rect className="source-tank__lid" x="4" y="4" width="72" height="8" rx="3" />
    </svg>
  );
}
