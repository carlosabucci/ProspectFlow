import type { Locale } from '@prospectflow/i18n';
import { ReportPage } from '../pages/report/index.tsx';
import { HomePage } from '../pages/home/index.tsx';
import { CentralPage } from '../pages/central/index.tsx';

export function AppRoute({
  path,
  locale,
  readOnly,
}: {
  path: string;
  locale: Locale;
  readOnly: boolean;
}) {
  if (path === '/relatorio') return <ReportPage locale={locale} />;
  if (path === '/central') return <CentralPage locale={locale} />;
  if (path === '/') {
    const requested = new URLSearchParams(location.search).get('tab') ?? 'dashboard';
    const tab = ['dashboard', 'planilhas', 'enviar', 'enriquecimento', 'crm'].includes(requested)
      ? requested
      : 'dashboard';
    return <HomePage tab={tab} locale={locale} readOnly={readOnly} />;
  }
  return null;
}
