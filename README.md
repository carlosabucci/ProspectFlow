# ProspectFlow

ProspectFlow is a Flask workspace for finding local businesses, reviewing lead data, exporting spreadsheets, and tracking follow-ups. The interface is in Brazilian Portuguese.

## Try it with fictional data

![ProspectFlow demo: opening Planilhas, previewing four fictional leads and viewing the CRM board](docs/demo/demo.gif)

[Dashboard screenshot](docs/demo/dashboard.png) · [Spreadsheet preview screenshot](docs/demo/spreadsheet-preview.png) · [CRM screenshot](docs/demo/crm.png)

```bash
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in PowerShell. Then:

```bash
python -m pip install -r requirements.txt
python -m scripts.demo
```

Open <http://127.0.0.1:5050>, choose **Planilhas**, then open or download `demo-leads.xlsx`. Open **CRM** to view the same leads by stage. The demo uses a temporary directory and four fictional leads. It does not need credentials, Playwright browser binaries, or provider accounts, and it cannot run live discovery or send messages.

## What the app does

| Flow | What to look at |
| --- | --- |
| Catalog and exports | Location and niche selection, spreadsheet listing, preview, and XLSX download |
| CRM and scoring | Status persistence via the API and rule-based lead scoring, covered by offline tests |
| External adapters | Discovery, enrichment, outreach, and LLM integrations are in the repo; they are not part of the demo or verified by CI |

## Develop

```bash
python -m pip install -r requirements-dev.txt
python -m scripts.check
```

See [architecture and boundaries](docs/architecture.md), the [parity matrix](docs/parity.md), [local operations](docs/operations.md), and the [architecture decision records](docs/adr/README.md).
