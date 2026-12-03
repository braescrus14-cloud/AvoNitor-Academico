import { useSyncExternalStore } from 'react';

import { currentTheme, subscribeTheme } from '@/lib/theme';

/**
 * Modo que se ve ahora (`lib/theme.js`). El componente se vuelve a pintar cuando cambia,
 * lo cambie la persona o el sistema.
 *
 * @returns {'light' | 'dark'}
 */
export function useTheme() {
  return useSyncExternalStore(subscribeTheme, currentTheme);
}
