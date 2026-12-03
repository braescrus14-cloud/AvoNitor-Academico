import { Icon } from '@/components/ui/Icon';
import { formatNumber } from '@/lib/format';

/** Cuatro decimales ubican un punto con ~11 m de error, suficiente para hallar un nodo. */
const COORDINATE_DECIMALS = 4;

/**
 * Coordenadas legibles y enlace que las abre en la aplicación de mapas del celular.
 *
 * @param {{ latitude: number, longitude: number }} props
 */
export function MapLink({ latitude, longitude }) {
  // Se fuerzan números y se codifica: un valor alterado en la API no puede agregar parámetros.
  const query = encodeURIComponent(`${Number(latitude)},${Number(longitude)}`);
  const url = `https://www.google.com/maps/search/?api=1&query=${query}`;
  return (
    <p className="row">
      <Icon name="pin" size={16} />
      <span>
        {formatNumber(latitude, COORDINATE_DECIMALS)},{' '}
        {formatNumber(longitude, COORDINATE_DECIMALS)}
      </span>
      <a className="link-action" href={url} target="_blank" rel="noopener noreferrer">
        Ver mapa
      </a>
    </p>
  );
}
