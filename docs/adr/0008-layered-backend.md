# ADR 0008: Layer the Python backend without changing workspace state

Status: accepted for the refactor.

## Decision

Keep Flask, one local process, the existing threads and SSE routes, and the current JSON/XLSX files. Flask and the console are adapters. CRM, catalog, workbook preview/download, event replay, enrichment and record/history use cases call injected ports. Domain rules have no network, framework or persistence dependency. `bootstrap/server.py` creates the application and wires services to their local adapters. `prospectflow.app` and `server` keep their checkout and installed import contracts.

The source checkout reads and writes data at the repository root, as before. An installed wheel resolves data separately under `~/.prospectflow`, unless `PROSPECTFLOW_HOME` is set. Wheel paths and the deployable app name are preserved.

## Checks and limits

Import Linter enforces the direction between the five layers and bans common framework, network, and storage dependencies from the two inner layers. The Python check also runs Ruff, strict mypy for the migrated logic and composition, and offline unit, integration and route-contract tests. The route snapshot fixes the public endpoint names, HTTP methods and paths. We exercise existing output and file formats with fictional fixtures and replace worker threads where the request test would otherwise start a live job.

Legacy provider and worker bodies still have explicit typing and lint exclusions, and the compatibility `core` package remains importable. These exclusions do not cover the new ports, use cases, domain rules, HTTP adapters or composition. They should be retired incrementally, with tests for each provider boundary. This refactor does not claim live-provider coverage or change CAPTCHA handling.
