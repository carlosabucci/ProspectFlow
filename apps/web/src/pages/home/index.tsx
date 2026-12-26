import type { Locale } from '@prospectflow/i18n';
import { Workbooks } from '@prospectflow/workbooks';

export function HomePage({ tab, locale }: { tab: string; locale: Locale }) {
  return tab === 'planilhas' ? <Workbooks locale={locale} /> : null;
}
