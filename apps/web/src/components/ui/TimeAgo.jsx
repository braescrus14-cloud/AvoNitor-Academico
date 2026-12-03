import { useNow } from '@/hooks/useNow';
import { formatDateTime, formatTimeAgo } from '@/lib/format';

/**
 * Hora relativa que avanza sola ("hace 12 s", "hace 3 min"). La fecha exacta queda en
 * `dateTime` y en el título, para quien la necesite.
 *
 * @param {{ value: string, className?: string }} props `value` en ISO 8601.
 */
export function TimeAgo({ value, className }) {
  const now = useNow();
  return (
    <time dateTime={value} title={formatDateTime(value)} className={className}>
      {formatTimeAgo(value, now)}
    </time>
  );
}
