import { createRoot } from 'react-dom/client';
import { defaultLocale, parseLocale } from '@prospectflow/i18n';
import '@prospectflow/ui-kit/styles.css';
import './workspace.css';
import { WorkspaceShell } from './shell.tsx';
import { AppRoute } from '../routes/app-route.tsx';
import { workspaceLocation } from '../routes/workspace-location.ts';
import monogram from './assets/monogram.png';

const params = new URLSearchParams(location.search);
const uri = location.pathname;
const view = workspaceLocation(uri, params);
const readOnly =
  document.body.dataset.demo === 'true' ||
  (import.meta.env.DEV && import.meta.env.VITE_PROSPECTFLOW_DEMO !== 'false');
const locale =
  parseLocale(params.get('lang')) ??
  parseLocale(document.documentElement.dataset.locale) ??
  defaultLocale;
document.documentElement.lang = locale;
const link = document.createElement('link');
link.rel = 'icon';
link.type = 'image/png';
link.href = monogram;
document.head.append(link);
const root = document.getElementById('root');
if (!root) throw new Error('Missing workspace root');
createRoot(root).render(
  <WorkspaceShell locale={locale} path={uri} area={view?.area}>
    <AppRoute view={view} locale={locale} readOnly={readOnly} />
  </WorkspaceShell>,
);
