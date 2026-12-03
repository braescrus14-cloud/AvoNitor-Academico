import logoIcon from '@/assets/brand/logo-icon.webp';
import logoWordmarkDark from '@/assets/brand/logo-wordmark-dark.webp';
import logoWordmark from '@/assets/brand/logo-wordmark.webp';
import { useTheme } from '@/hooks/useTheme';

/** Proporción del logo horizontal exportado de docs/marca/LogoV1.jpeg (ancho / alto). */
const WORDMARK_RATIO = 1044 / 240;

/**
 * Logo oficial de AvoNitor (docs/marca/LogoV1.jpeg): la A verde con la hoja y el nombre en
 * verde noche. En superficies que siguen el modo claro u oscuro (`lib/theme.js`) cambia
 * sola a la versión de letras claras; `onDark` la fija para superficies que siempre son oscuras.
 *
 * @param {{ size?: number, showName?: boolean, onDark?: boolean, className?: string }} props
 *   `size` es el alto en px (mínimo 24 según la guía); `showName` muestra el nombre completo
 *   y, si es `false`, solo la A con la hoja.
 */
export function Logo({ size = 32, showName = true, onDark = false, className = '' }) {
  const dark = useTheme() === 'dark';
  if (!showName) {
    return (
      <span className={`logo ${className}`}>
        <img src={logoIcon} width={size} height={size} alt="AvoNitor" />
      </span>
    );
  }

  const width = Math.round(size * WORDMARK_RATIO);
  return (
    <span className={`logo ${className}`}>
      <img
        src={onDark || dark ? logoWordmarkDark : logoWordmark}
        width={width}
        height={size}
        alt="AvoNitor"
      />
    </span>
  );
}
