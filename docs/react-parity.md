# React cutover parity

This records verified preview coverage and remaining checks. The wheel must pass its own tests outside the checkout before the legacy templates or assets are removed.

| Existing route/view | React owner | Verified in Vite preview with disposable fixtures | Still verify before removing legacy |
| --- | --- | --- | --- |
| `/`, `/?tab=dashboard` | `prospecting` | City/niche filters, settings focus, confirmation/cancel, exact outgoing payload, stats, deltas, SSE progress and observed trend | Installed demo idle state, status through reconnect, stop against fixture, cross-tab controls, approved widget layout and date breakdown |
| `/?tab=planilhas` | `workbooks` | Listing, XLSX preview, Escape and focus restoration, actual synthetic XLSX download | Wheel loading, file-added refresh behavior, horizontal table keyboard scrolling |
| `/?tab=enviar` | `outreach` | Spreadsheet/channel validation, default priority/project, exact request and template payload | Installed demo prevents start; confirm stop, log reset, local configuration without live providers |
| `/?tab=enviar` Auto Conversa | `conversations` | Existing settings, tab semantics, six-field save, history, logs and dialog focus | Installed demo restrictions, start/stop and SSE reconnect with fixtures |
| `/?tab=enriquecimento` | `enrichment` | Six payloads, missing input focus, HTTP errors and transport error, mobile layout | Installed demo sends no lookup; known original email/telephone key mismatch remains for a separate behavior change |
| `/?tab=crm` | `crm` | Filter, note and status changes, focus after move and durable reload against disposable data | Installed demo blocks edits; actual local write flow in existing test fixture |
| `/central` | `catalog` | Load, filter, clear, narrow internal scrolling | Wheel asset loading and locale continuity |
| `/relatorio` | `report` | Totals, language selection and mobile layout | Wheel asset loading and locale continuity |

Shared cutover checks: all 39 application routes and methods, 404 behavior, locale query before the HttpOnly cookie, shipped relative/static URLs, regular/demonstration CLI, unchanged workbook storage, read-only demo, and no external provider calls. The original browser's manual interstitial status field names disagree with the backend; the refactor must not change provider behavior or automate solving it. No standalone exported HTML report was found; the report is a page and HTTP JSON, while XLSX exports use OpenPyXL.
