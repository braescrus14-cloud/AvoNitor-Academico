import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import { App } from '@/app/App';
import { initTheme } from '@/lib/theme';
import '@/styles/global.css';
import '@/components/ui/ui-controls.css';
import '@/components/ui/ui-surfaces.css';
import '@/components/ui/ui-live.css';
import '@/components/ui/ui-console.css';
import '@/components/ui/ui-trends.css';

initTheme();

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
