# Architecture

ProspectFlow starts as a local Flask monolith. The browser and Flask share a process boundary with no service broker; Flask routes call Python modules and read local files. The demo reuses the public UI and a subset of its read routes, but supplies a separate temporary workbook and blocks writes and live integrations.

```mermaid
flowchart LR
    Browser["Browser: Flask template and JS"] -->|"HTTP requests"| Routes["Flask routes"]
    Routes -->|"JSON and XLSX"| Browser
    Routes --> State["In-process worker state"]
    State -->|"SSE progress"| Browser
    Routes --> Adapters["Workbook and CRM HTTP adapters"]
    Adapters --> Files["Local XLSX and JSON"]
    Routes --> Rules["Lead scoring"]
    State --> Providers["Live external integrations, not used by the demo"]
    Demo["Read-only demo allowlist"] --> Routes
```

## Current boundaries

| Path | Responsibility |
| --- | --- |
| `apps/api/src/prospectflow/bootstrap/server.py` (legacy `server.py` shim) | Flask route registration, worker orchestration, in-memory progress, path configuration |
| `apps/api/src/prospectflow/interfaces/http/` | Workbook and CRM HTTP response adapters |
| `apps/api/src/prospectflow/infrastructure/storage/` | CRM JSON persistence without Flask imports |
| `apps/api/src/core/discovery.py`, `apps/api/src/core/scraper.py`, `apps/api/src/core/enricher.py` | Catalog, discovery and enrichment |
| `apps/api/src/core/lead_scorer.py` | Lead scoring |
| `apps/api/src/core/email_generator.py`, `apps/api/src/core/email_sender.py`, `apps/api/src/core/whatsapp.py` | Outreach content and provider adapters; not exercised offline |
| `apps/api/src/prospectflow/templates/` | Product views, shared workspace configuration and translation wiring |
| `apps/api/src/prospectflow/static/` | Feature-specific styles, ES modules, event bindings and SSE presentation |
| `apps/api/src/prospectflow/ui_kit/` | Standalone Flask distribution: workspace shell, Jinja macros, shared tokens and local fonts |
| `scripts/demo.py`, `scripts/capture_demo.py`, `apps/api/tests/` | Demo allowlist and capture, reproducible fixtures, characterization |

The measured baseline at `6c755f9`: 41 Flask route declarations; `server.py` has 2,300 lines and the dashboard template has 2,759. The tests start at behavior boundaries rather than asserting on this layout.

## Proposed direction

The workbook and CRM routes now delegate to HTTP adapters. The CRM state adapter receives paths explicitly and does not import Flask; a test enforces this dependency direction. The entrypoint is 2,159 lines after this slice. Keep the single process, routes, SSE, and XLSX/JSON contracts until there is evidence for changing them. Keep provider calls out of fixture runs. See [ADR 0001](adr/0001-modular-monolith.md) and [ADR 0002](adr/0002-local-demo-boundary.md).

The UI kit does not import app code. The app registers it and supplies the product routes, translations, labels and values. Client-side dashboard trends use successive real SSE counts from the current browser session; they do not imply historic data. See [ADR 0006](adr/0006-standalone-ui-kit.md).
