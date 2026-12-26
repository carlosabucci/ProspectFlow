import type { Locale } from '@prospectflow/i18n';
import { EnrichmentPage } from '@prospectflow/enrichment';
import { LeadBoard } from '@prospectflow/crm';
import { Workbooks } from '@prospectflow/workbooks';

export function HomePage({
  tab,
  locale,
  readOnly,
}: {
  tab: string;
  locale: Locale;
  readOnly: boolean;
}) {
  if (tab === 'planilhas') return <Workbooks locale={locale} />;
  if (tab === 'crm') return <LeadBoard locale={locale} readOnly={readOnly} />;
  if (tab === 'enriquecimento') return <EnrichmentPage locale={locale} readOnly={readOnly} />;
  return null;
}
