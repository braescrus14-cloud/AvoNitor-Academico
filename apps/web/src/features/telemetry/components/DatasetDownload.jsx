import { toast } from 'sonner';

import { Button } from '@/components/ui/Button';
import { errorReason } from '@/lib/api/client';

import { useDownloadDataset } from '../api';
import { rangeFromPreset } from '../period';

/**
 * Descarga en CSV, hora por hora, el periodo del histórico del primer nodo elegido: lo que
 * se ve en las gráficas, para abrirlo en una hoja de cálculo. «En vivo» descarga las
 * últimas 24 h.
 *
 * @param {{
 *   nodeId?: string,
 *   nodeName?: string,
 *   range: { from: string, to: string } | null,
 *   isLive: boolean,
 * }} props
 */
export function DatasetDownload({ nodeId, nodeName, range, isLive }) {
  const download = useDownloadDataset();
  const span = isLive ? null : range;
  const ready = Boolean(nodeId) && (isLive || Boolean(range));

  function start() {
    download.mutate(
      { nodeId, range: span ?? rangeFromPreset('24h') },
      {
        onSuccess: (name) => toast.success('Datos descargados', { description: name }),
        onError: (error) =>
          toast.error('No se pudo descargar', { description: errorReason(error) }),
      },
    );
  }

  return (
    <div className="field history-toolbar__group dataset-download">
      <span className="field__label">Datos</span>
      <Button
        variant="secondary"
        icon="download"
        onClick={start}
        disabled={!ready || download.isPending}
      >
        {download.isPending ? 'Descargando…' : 'Descargar CSV'}
      </Button>
      {nodeName && (
        <span className="muted dataset-download__hint">
          {nodeName}, por hora{isLive ? ', últimas 24 h' : ''}
        </span>
      )}
    </div>
  );
}
