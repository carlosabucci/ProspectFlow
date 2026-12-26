import type { Locale } from '@prospectflow/i18n';
import { EnrichmentPage } from '@prospectflow/enrichment';
import { LeadBoard } from '@prospectflow/crm';
import { Dashboard } from '@prospectflow/prospecting';
import { Workbooks } from '@prospectflow/workbooks';

import { DeliveryPage } from '../delivery/index.tsx';

export function HomePage({
  tab,
  locale,
  readOnly,
}: {
  tab: string;
  locale: Locale;
  readOnly: boolean;
}) {
  if (tab === 'enviar') return <DeliveryPage locale={locale} readOnly={readOnly} />;
  if (tab === 'dashboard') return <Dashboard locale={locale} readOnly={readOnly} />;
  if (tab === 'planilhas') return <Workbooks locale={locale} readOnly={readOnly} />;
  if (tab === 'crm') return <LeadBoard locale={locale} readOnly={readOnly} />;
  if (tab === 'enriquecimento') return <EnrichmentPage locale={locale} readOnly={readOnly} />;
  return null;
}
