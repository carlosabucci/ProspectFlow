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
  if (path === '/')
    return (
      <HomePage
        tab={new URLSearchParams(location.search).get('tab') ?? 'dashboard'}
        locale={locale}
        readOnly={readOnly}
      />
    );
  return null;
}
