![carlosabucci/ProspectFlow](docs/repo-card.svg)

# ProspectFlow

ProspectFlow is a Flask workspace for finding local businesses, reviewing lead data, exporting spreadsheets, and tracking follow-ups. The interface opens in Brazilian Portuguese. Use PT or EN in the workspace navigation to switch to English or back.

## Try it with fictional data

![ProspectFlow demo: opening Planilhas, previewing four fictional leads and viewing the CRM board and opening the lead catalog](docs/demo/demo.gif)

[Dashboard screenshot](docs/demo/dashboard.png) · [Spreadsheet preview screenshot](docs/demo/spreadsheet-preview.png) · [CRM screenshot](docs/demo/crm.png) · [Lead catalog screenshot](docs/demo/catalog.png)

```bash
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in PowerShell. Then:

```bash
python -m pip install .
prospectflow-demo
```

Open <http://127.0.0.1:5050>, choose **CRM → Planilhas**, then open or download `demo-leads.xlsx`. Open **CRM → Funil** to view the same leads by stage. The demo uses a temporary directory and four fictional leads. It does not need credentials, Playwright browser binaries, or provider accounts, and it cannot run live discovery or send messages.

## What the app does

| Flow | What to look at |
| --- | --- |
| Catalog and exports | Location and niche selection, spreadsheet listing, preview, and XLSX download |
| CRM and scoring | Status persistence via the API and rule-based lead scoring, covered by offline tests |
| External adapters | Discovery, enrichment, outreach, and LLM integrations are in the repo; they are not part of the demo or verified by CI |

## Install locally

From a source checkout, `python -m pip install .` installs the `prospectflow` and `prospectflow-demo` commands. Run `prospectflow --no-browser` to start the regular app on loopback, or `prospectflow-demo` for fictional data only. The older checkout commands `python server.py` and `python -m scripts.demo` still work.

```bash
python -m pip wheel --no-deps --wheel-dir dist .
```

The wheel bundles Python code, the built React UI, translations and local assets. It does not include credentials, state, lead files or browser profiles. An installed app writes to `~/.prospectflow` by default; set `PROSPECTFLOW_HOME` to point it at a different local workspace. No Node installation is needed to install or run the app. No package has been published to a registry.

## Reuse the UI kit

The reusable [React UI kit](packages/ui-kit/) lives in the pnpm workspace. It provides the shared page shell, cards and other components without importing the product, Flask or provider code.

## Develop

```bash
uv sync --locked
uv run --locked python -m scripts.check
uv run --locked python -m playwright install chromium
uv run --locked python -m scripts.check_browser
uv run --locked python -m scripts.check_package
pnpm install --frozen-lockfile
pnpm check:ui
pnpm web:bundle:check
pnpm dev demo
```

`pnpm dev demo` builds the React UI and serves it with the read-only API on port 5050. `pnpm dev real` builds and serves both with your local workspace on port 5000. Restart the command after UI edits to rebuild.

See [architecture and boundaries](docs/architecture.md), the [parity matrix](docs/parity.md), [local operations](docs/operations.md), and the [architecture decision records](docs/adr/README.md).

See [UI development and visual checks](docs/ui.md) for the component boundary, local fixtures and the visual review loop.
