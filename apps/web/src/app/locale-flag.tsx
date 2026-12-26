import type { Locale } from '@prospectflow/i18n';

export function LocaleFlag({ locale }: { locale: Locale }) {
  return (
    <svg className="locale-flag" viewBox="0 0 28 28" aria-hidden="true" focusable="false">
      {locale === 'pt-BR' ? (
        <>
          <path fill="#078647" d="M0 0h28v28H0z" />
          <path fill="#ffdf36" d="M14 4 27 14 14 24 1 14z" />
          <circle cx="14" cy="14" r="5.6" fill="#173478" />
          <path fill="none" stroke="#fff" strokeWidth="1.25" d="M8.8 12.7c3-.8 7.1.2 10.4 2.5" />
        </>
      ) : (
        <>
          <path fill="#163262" d="M0 0h28v28H0z" />
          <path stroke="#fff" strokeWidth="4.5" d="m-1 2 30 24m0-24L-1 26" />
          <path stroke="#ce243c" strokeWidth="1.6" d="m-1 2 30 24m0-24L-1 26" />
          <path stroke="#fff" strokeWidth="8" d="M14 0v28M0 14h28" />
          <path stroke="#ce243c" strokeWidth="4.6" d="M14 0v28M0 14h28" />
        </>
      )}
    </svg>
  );
}
