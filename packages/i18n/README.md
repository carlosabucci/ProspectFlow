# i18n

Use `@prospectflow/i18n` for the `pt-BR` and `en` catalogs and locale identifiers. `translate(locale, key)` checks keys at compile time. `translateExisting` is a bridge for legacy display text that already fell back to the input string; it must not translate lead data. The app determines locale via `?lang=` and its existing browser cookie. The package contains no persistence or API locale logic.

`pnpm --filter @prospectflow/i18n test` verifies that the catalogs have exactly the same keys. Add a new message to both catalogs in the same commit.
