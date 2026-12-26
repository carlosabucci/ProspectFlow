import type { ReactNode } from 'react';
import { locales } from '../catalog.ts';
import type { Locale } from '../catalog.ts';

export function LocaleSwitcher({
  locale,
  label,
  href,
  icon,
  className,
}: {
  locale: Locale;
  label: string;
  href: (target: Locale) => string;
  icon?: (target: Locale) => ReactNode;
  className?: string;
}) {
  return (
    <nav className={className ?? 'ui-locale'} aria-label={label}>
      {locales.map((target) => (
        <a
          href={href(target)}
          key={target}
          aria-current={locale === target ? 'true' : undefined}
          hrefLang={target}
          lang={target}
          aria-label={target === 'pt-BR' ? 'Português do Brasil' : 'English'}
        >
          {icon?.(target)}
          <span className="locale-label">{target === 'pt-BR' ? 'PT' : 'EN'}</span>
        </a>
      ))}
    </nav>
  );
}
