import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { AppShell } from '@prospectflow/ui-kit';
import { translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { Icon } from './icons.tsx';
import monogram from './assets/monogram.svg';
import wordmark from './assets/wordmark.svg';

const compactPreference = 'prospectflow:compact-rail';
const primaryTabs = [
  ['dashboard', 'Dashboard', 'dashboard'],
  ['planilhas', 'Planilhas', 'table'],
  ['enviar', 'Enviar', 'send'],
  ['enriquecimento', 'Enriquecimento', 'enrich'],
  ['crm', 'CRM', 'pipeline'],
] as const;

export function WorkspaceShell({
  locale,
  path,
  children,
}: {
  locale: Locale;
  path: string;
  children: ReactNode;
}) {
  const t = (source: string) => translateExisting(locale, source);
  const [compact, setCompact] = useState(() => {
    try {
      return localStorage.getItem(compactPreference) === 'true';
    } catch {
      return false;
    }
  });
  useEffect(() => {
    document.body.classList.toggle('pf-rail-compact', compact);
    try {
      localStorage.setItem(compactPreference, String(compact));
    } catch {
      /* optional preference */
    }
  }, [compact]);
  const homeTab =
    path === '/' ? (new URLSearchParams(location.search).get('tab') ?? 'dashboard') : '';
  const localeHref = (value: Locale) => {
    const params = new URLSearchParams(location.search);
    params.set('lang', value);
    return `${path}?${params}`;
  };
  const compactLabel = t(compact ? 'Expandir barra lateral' : 'Recolher barra lateral');
  const brand = (
    <a className="pf-brand" href="/" aria-label="ProspectFlow">
      <img className="pf-brand-wordmark" src={wordmark} width="155" height="31" alt="" />
      <img className="pf-brand-icon" src={monogram} width="38" height="38" alt="" />
    </a>
  );
  const railControls = (
    <button
      className="pf-rail-toggle"
      id="workspace-rail-toggle"
      type="button"
      aria-controls="workspace-rail"
      aria-expanded={!compact}
      aria-label={compactLabel}
      title={compactLabel}
      onClick={() => setCompact(!compact)}
    >
      <Icon name="sidebar" size={15} />
    </button>
  );
  const navigation = (
    <>
      <nav className="ui-nav tab-nav" aria-label={t('Áreas do ProspectFlow')}>
        <p className="ui-nav-label">{t('Área de trabalho')}</p>
        {primaryTabs.map(([id, text, glyph]) => (
          <a
            key={id}
            className="ui-nav-item"
            title={t(text)}
            data-nav={id}
            aria-current={homeTab === id ? 'page' : undefined}
            href={`/?tab=${id}${locale === 'en' ? '&lang=en' : ''}`}
          >
            <Icon name={glyph} />
            <span>{t(text)}</span>
          </a>
        ))}
      </nav>
      <nav className="ui-nav" aria-label={t('Consultas')}>
        <p className="ui-nav-label">{t('Consultas')}</p>
        <a
          className="ui-nav-item"
          title={t('Central de Leads')}
          href="/central"
          aria-current={path === '/central' ? 'page' : undefined}
        >
          <Icon name="catalog" />
          <span>{t('Central de Leads')}</span>
        </a>
        <a
          className="ui-nav-item"
          title={t('Relatório de envios')}
          href="/relatorio"
          aria-current={path === '/relatorio' ? 'page' : undefined}
        >
          <Icon name="report" />
          <span>{t('Relatório de envios')}</span>
        </a>
      </nav>
    </>
  );
  const footer = (
    <div className="ui-footer-row">
      <nav className="locale-switcher" aria-label={t('Idioma')}>
        <a
          href={localeHref('pt-BR')}
          hrefLang="pt-BR"
          lang="pt-BR"
          aria-label="Português do Brasil"
          aria-current={locale === 'pt-BR' ? 'true' : undefined}
        >
          PT
        </a>
        <a
          href={localeHref('en')}
          hrefLang="en"
          lang="en"
          aria-label="English"
          aria-current={locale === 'en' ? 'true' : undefined}
        >
          EN
        </a>
      </nav>
    </div>
  );
  const context = (
    <>
      <Icon name="dashboard" size={15} />
      <a href="/">{t('Área de trabalho')}</a>
      <Icon name="chevron" size={12} />
      {t(primaryTabs.find(([id]) => id === homeTab)?.[1] ?? 'Consultas')}
    </>
  );
  return (
    <AppShell
      logo={brand}
      skipLabel={t('Ir para o conteúdo')}
      navigation={navigation}
      footer={footer}
      railControls={railControls}
      context={context}
    >
      {children}
    </AppShell>
  );
}
