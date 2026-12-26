# Enrichment

React UI for the six legacy lookups on `/?tab=enriquecimento`. The app passes locale and demo read-only state. The feature does not own provider logic and uses the generated HTTP client.

The classic phone and email forms send `telefone` and `dominio`, while their handlers read `numero` and `url`. This migration deliberately keeps the existing payloads and the resulting server validation errors. A change to make both forms work belongs in a separate bug fix. Browser tests intercept all six requests; they do not reach external services.
