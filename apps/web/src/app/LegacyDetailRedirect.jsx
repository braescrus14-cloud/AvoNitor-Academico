import { Navigate, useParams } from 'react-router';

import { nodeDetailLink, reportDetailLink } from './routes';

/**
 * Lleva una dirección vieja con identificador (`/finca/nodos/:nodeId`, `/reportes/:reportId`)
 * a la nueva sin él: el identificador pasa al estado de la navegación y deja de verse en la
 * barra de direcciones. Así no se rompen los enlaces guardados.
 *
 * @param {{ kind: 'node' | 'report' }} props
 */
export function LegacyDetailRedirect({ kind }) {
  const { nodeId, reportId } = useParams();
  const { to, state } = kind === 'node' ? nodeDetailLink(nodeId) : reportDetailLink(reportId);
  return <Navigate to={to} state={state} replace />;
}
