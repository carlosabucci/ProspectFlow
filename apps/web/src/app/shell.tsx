import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { AppShell } from '@prospectflow/ui-kit';
import { LocaleSwitcher, translateExisting } from '@prospectflow/i18n';
import type { Locale } from '@prospectflow/i18n';
import { Icon } from './icons.tsx';
import { LocaleFlag } from './locale-flag.tsx';
import monogram from './assets/monogram.png';
import wordmark from './assets/wordmark.png';

const compactPreference = 'prospectflow:compact-rail';
const primaryTabs = [
  ['dashboard', 'Dashboard', 'dashboard'],
  ['enviar', 'Enviar', 'send'],
  ['crm', 'CRM', 'pipeline'],
] as const;

export function WorkspaceShell({
  locale,
  path,
  area,
  children,
}: {
  locale: Locale;
  path: string;
  area: string | undefined;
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
    <nav className="ui-nav tab-nav" aria-label={t('Áreas do ProspectFlow')}>
      <p className="ui-nav-label">{t('Área de trabalho')}</p>
      {primaryTabs.map(([id, text, glyph]) => (
        <a
          key={id}
          className="ui-nav-item"
          title={t(text)}
          data-nav={id}
          aria-current={area === id ? 'page' : undefined}
          href={`/?tab=${id}${locale === 'en' ? '&lang=en' : ''}`}
        >
          <Icon name={glyph} />
          <span>{t(text)}</span>
        </a>
      ))}
    </nav>
  );
  const footer = (
    <div className="ui-footer-row">
      <LocaleSwitcher
        locale={locale}
        label={t('Idioma')}
        href={localeHref}
        icon={(target) => <LocaleFlag locale={target} />}
        className="locale-switcher"
      />
    </div>
  );
  const context = (
    <>
      <Icon name="dashboard" size={15} />
      <a href="/">{t('Área de trabalho')}</a>
      <Icon name="chevron" size={12} />
      {t(primaryTabs.find(([id]) => id === area)?.[1] ?? 'Dashboard')}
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
