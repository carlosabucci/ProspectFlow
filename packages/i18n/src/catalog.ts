import en from './locales/en.json' with { type: 'json' };
import ptBR from './locales/pt-BR.json' with { type: 'json' };

export const locales = ['pt-BR', 'en'] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = 'pt-BR';
export type TranslationKey = keyof typeof ptBR;
export const catalogs: Record<Locale, Record<TranslationKey, string>> = { 'pt-BR': ptBR, en };

export function parseLocale(value?: string | null): Locale | undefined {
  const position = value?.toLowerCase();
  return locales.find((locale) => locale.toLowerCase() === position);
}

export function translate(locale: Locale, key: TranslationKey): string {
  return catalogs[locale][key];
}

export function translateExisting(locale: Locale, source: string): string {
  return Object.hasOwn(catalogs[locale], source)
    ? translate(locale, source as TranslationKey)
    : source;
}

export function numberFormatter(locale: Locale, options?: Intl.NumberFormatOptions) {
  return new Intl.NumberFormat(locale, options);
}

export function dateFormatter(locale: Locale, options?: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat(locale, options);
}
