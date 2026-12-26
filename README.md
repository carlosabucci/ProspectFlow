# ProspectFlow

ProspectFlow is a Flask workspace for finding local businesses, reviewing lead data, exporting spreadsheets, and tracking follow-ups. The interface opens in Brazilian Portuguese. Use PT or EN in the header to switch to English or back.

## Try it with fictional data

![ProspectFlow demo: opening Planilhas, previewing four fictional leads and viewing the CRM board](docs/demo/demo.gif)

[Dashboard screenshot](docs/demo/dashboard.png) · [Spreadsheet preview screenshot](docs/demo/spreadsheet-preview.png) · [CRM screenshot](docs/demo/crm.png)

```bash
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in PowerShell. Then:

```bash
python -m pip install .
prospectflow-demo
```

Open <http://127.0.0.1:5050>, choose **Planilhas**, then open or download `demo-leads.xlsx`. Open **CRM** to view the same leads by stage. The demo uses a temporary directory and four fictional leads. It does not need credentials, Playwright browser binaries, or provider accounts, and it cannot run live discovery or send messages.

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

The wheel bundles code and templates only. It does not include credentials, state, lead files or browser profiles. An installed app writes to `~/.prospectflow` by default; set `PROSPECTFLOW_HOME` to point it at a different local workspace. No package has been published to a registry.

## Develop

```bash
python -m pip install -r requirements-dev.txt
python -m scripts.check
```

See [architecture and boundaries](docs/architecture.md), the [parity matrix](docs/parity.md), [local operations](docs/operations.md), and the [architecture decision records](docs/adr/README.md).
