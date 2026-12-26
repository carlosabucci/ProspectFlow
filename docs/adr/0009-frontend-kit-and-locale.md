# ADR 0009: Type the UI kit and locale catalogs without changing routing

Status: accepted.

The React UI kit takes content from its caller and only owns reusable structure and styling. Tokens and theme overrides are separate from the app, with light as the current app default. The English catalog and the Brazilian Portuguese source strings are ported without introducing locales or changing `?lang=en`. The shared catalog type and a runtime key-set check catch drift, while the compatibility translator preserves historical fallback for dynamically rendered legacy text.

The React kit, stories, and translations can build before the Flask UI switches to React. During that transition the separately installable legacy wheel still works. Removing it only after feature parity keeps the Python app installable and leaves the baseline available to compare.
