import type { Locale } from '@prospectflow/i18n';
import { ReportPage } from '../pages/report/index.tsx';
import { CentralPage } from '../pages/central/index.tsx';

export function AppRoute({ path, locale }: { path: string; locale: Locale }) {
  if (path === '/relatorio') return <ReportPage locale={locale} />;
  if (path === '/central') return <CentralPage locale={locale} />;
  return null;
}
