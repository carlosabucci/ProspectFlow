# Frontend configuration

The TypeScript base uses strict mode and workspace packages extend it. ESLint classifies the workspace UI, translations, API client, contracts and individual features. UI kit and i18n cannot import product packages; features cannot import one another. Prettier uses one repository configuration. Published imports go through the owning package's exports.
