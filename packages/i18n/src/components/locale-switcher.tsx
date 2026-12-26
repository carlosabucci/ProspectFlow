import { locales } from '../catalog.ts';
import type { Locale } from '../catalog.ts';

export function LocaleSwitcher({
  locale,
  label,
  href,
}: {
  locale: Locale;
  label: string;
  href: (target: Locale) => string;
}) {
  return (
    <nav className="ui-locale" aria-label={label}>
      {locales.map((target) => (
        <a
          href={href(target)}
          key={target}
          aria-current={locale === target ? 'true' : undefined}
          hrefLang={target}
        >
          {target === 'pt-BR' ? 'PT' : 'EN'}
        </a>
      ))}
    </nav>
  );
}
