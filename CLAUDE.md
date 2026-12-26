# ProspectFlow contributor guide

ProspectFlow is a local Flask workspace for lead research, exports and CRM. Use the read-only demo with fictional data; it does not need provider accounts.

## Where things live

- `apps/api/src/prospectflow/bootstrap/server.py` (with a `server.py` compatibility entrypoint): composition, route registration, legacy worker state and entrypoint. It is the contract surface, not the place for new domain logic.
- `apps/api/src/prospectflow/interfaces/http/`: workbook and CRM HTTP adapters. Pass filesystem paths from the entrypoint.
- `apps/api/src/prospectflow/infrastructure/storage/`: local persistence. Do not import Flask, web adapters, or `server` here.
- `apps/api/src/core/`: existing discovery, enrichment, scoring and external-provider code. Do not import `server` or `templates` from core.
- `apps/api/src/prospectflow/templates/` and `apps/api/src/prospectflow/static/`: browser views and feature behavior. Treat route methods, payloads and `data-*` values as contracts.
- `apps/api/src/prospectflow/ui_kit/`: installable Jinja shell and visual primitives. Do not import product code here.
- `scripts/`: checks and the isolated demo. `apps/api/tests/` holds HTTP and storage characterization with temporary fixtures.
- `docs/`: architecture, parity evidence, operations and decisions.

## Checks

- Install development dependencies: `uv sync --locked`. Legacy checkout installs using pip still work.
- Python: `uv run --locked python -m scripts.check` (lint, format, types, tests, compilation and dependency consistency).
- Frontend: `pnpm install --frozen-lockfile` and `pnpm check:ui` (warnings fail the build). Run `uv run --locked python -m scripts.check_browser` with Chromium and `uv run --locked python -m scripts.check_package` for both wheel targets.
- See `docs/ui.md` for the fixture, visual plan and capture commands.
- Local development: `python server.py --no-browser`. Loopback by default; use `--lan` only on a trusted network.
- Demo: `python -m scripts.demo`, localhost only; do not invoke external integrations in tests or capture media from real contacts.

## Changes

- Characterize the behavior at the HTTP or file boundary before changing internals. Preserve response shapes, XLSX columns, file names and status identifiers. If the behavior itself needs a fix, separate that change from extraction.
- Use English for new internal identifiers; keep existing public Portuguese fields and UI wording.
- Keep secrets and generated private data out of git. Never commit `.env`, credentials, session state or real contact data.
- Use one small change per commit, `gitmoji type(scope): description`, under `carlosabucci` without co-author trailers. Work in branches; no direct changes to `main`, force pushes or merging before review.
