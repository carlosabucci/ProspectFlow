import type { Locale } from '@prospectflow/i18n';
import { translateExisting } from '@prospectflow/i18n';
import { Dashboard } from '@prospectflow/prospecting';
import { LeadBoard } from '@prospectflow/crm';
import { Workbooks } from '@prospectflow/workbooks';
import { LeadCatalog } from '@prospectflow/catalog';
import { OutreachReport } from '@prospectflow/report';
import { Icon } from '../app/icons.tsx';
import { DeliveryPage } from '../pages/delivery/index.tsx';
import { crmSections } from './workspace-location.ts';
import type { WorkspaceLocation } from './workspace-location.ts';

export function AppRoute({
  view,
  locale,
  readOnly,
}: {
  view: WorkspaceLocation | null;
  locale: Locale;
  readOnly: boolean;
}) {
  if (view?.area === 'dashboard') return <Dashboard locale={locale} readOnly={readOnly} />;
  if (view?.area === 'enviar') return <DeliveryPage locale={locale} readOnly={readOnly} />;
  if (view?.area !== 'crm') return null;
  const t = (source: string) => translateExisting(locale, source);
  const section = view.section;
  const content = {
    funil: <LeadBoard locale={locale} readOnly={readOnly} />,
    planilhas: <Workbooks locale={locale} readOnly={readOnly} />,
    central: <LeadCatalog locale={locale} />,
    relatorio: <OutreachReport locale={locale} />,
  }[section];
  return (
    <div className="crm-hub">
      <nav className="crm-hub-nav" aria-label={t('Áreas do CRM')}>
        {crmSections.map(([id, label, icon]) => (
          <a
            key={id}
            aria-current={id === section ? 'page' : undefined}
            href={`/?tab=crm&section=${id}${locale === 'en' ? '&lang=en' : ''}`}
          >
            <Icon name={icon} size={16} />
            <span>{t(label)}</span>
          </a>
        ))}
      </nav>
      {content}
    </div>
  );
}
