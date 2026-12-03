import { buildSparkline } from '@/lib/sparkline';

/** Ancho del sistema de coordenadas; el SVG se estira al ancho del contenedor. */
const VIEW_WIDTH = 100;

/**
 * Mini gráfica de las últimas lecturas de una variable, con el color de la variable y un
 * punto en la lectura más reciente que emite una onda cada vez que llega una nueva. Muestra
 * la forma de la serie (sube, baja, se mantiene), no su escala: el valor va al lado en texto.
 *
 * @param {{
 *   values: (number | null)[],
 *   tone: string,
 *   label: string,
 *   pulseKey?: string,
 *   muted?: boolean,
 *   height?: number,
 * }} props `tone` es el sufijo de `--var-<tone>`; `label` describe la gráfica para lectores
 *   de pantalla; `pulseKey` (p. ej. la fecha de la última lectura) dispara la onda.
 */
export function Sparkline({ values, tone, label, pulseKey, muted = false, height = 36 }) {
  const shape = buildSparkline(values, { width: VIEW_WIDTH, height });
  const classes = ['sparkline', muted && 'sparkline--muted'].filter(Boolean).join(' ');
  // Con CSS `d` la línea se desliza a su nueva forma donde el navegador lo permite.
  const pathStyle = (d) => ({ d: `path('${d}')` });

  return (
    <div
      className={classes}
      style={{ '--spark-color': `var(--var-${tone})`, height }}
      role="img"
      aria-label={label}
    >
      {shape ? (
        <>
          <svg
            viewBox={`0 0 ${VIEW_WIDTH} ${height}`}
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path className="sparkline__area" d={shape.area} style={pathStyle(shape.area)} />
            <path
              className="sparkline__line"
              d={shape.line}
              style={pathStyle(shape.line)}
              vectorEffect="non-scaling-stroke"
            />
          </svg>
          {/* El punto va fuera del SVG para que no se deforme al estirarlo. */}
          <span
            className="sparkline__dot"
            style={{
              left: `${(shape.last.x / VIEW_WIDTH) * 100}%`,
              top: `${(shape.last.y / height) * 100}%`,
            }}
            aria-hidden="true"
          >
            {!muted && <span key={pulseKey} className="sparkline__ping" />}
          </span>
        </>
      ) : (
        <span className="sparkline__empty">Reuniendo lecturas…</span>
      )}
    </div>
  );
}
