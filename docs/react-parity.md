# React cutover parity

The React candidate wheel was installed outside the checkout and all seven views rendered in Chromium with Node unavailable to the app, before removal of the legacy templates and assets. The final wheel passed again after removal; it renders the existing HTML routes in both modes, keeps the demo read-only, and leaves unknown API paths at 404. The following flow coverage uses disposable fixtures.

| Existing route/view | React owner | Verified via browser tests with disposable fixtures | Remaining on the fixture or operational side |
| --- | --- | --- | --- |
| `/`, `/?tab=dashboard` | `prospecting` | City/niche filters, settings focus, confirmation/cancel, exact outgoing payload, stats, deltas, SSE progress observed trend, draggable widgets and date breakdown | Status through reconnect, stop against fixture, cross-tab controls |
| `/?tab=crm&section=planilhas`, legacy `/?tab=planilhas` | `workbooks` | Listing, XLSX preview, Escape and focus restoration, actual synthetic XLSX download | File-added refresh behavior, horizontal table keyboard scrolling |
| `/?tab=enviar` | `outreach` | Spreadsheet/channel validation, default priority/project, exact request and template payload | Confirm stop, log reset, local configuration without live providers |
| `/?tab=enviar` Auto Conversa | `conversations` | Existing settings, tab semantics, six-field save, history, logs and dialog focus | Start/stop and SSE reconnect with fixtures |
| Legacy `/?tab=enriquecimento` | `prospecting` | Removed from UI by request; old link opens the dashboard. Existing enrichment API remains available without a UI caller. | Defensive provider testing remains offline |
| `/?tab=crm` | `crm` | Filter, note and status changes, focus after move and durable reload against disposable data | Provider services are not part of the CRM checks |
| `/?tab=crm&section=central`, legacy `/central` | `catalog` | Load, filter, clear, narrow internal scrolling | None for this cutover |
| `/?tab=crm&section=relatorio`, legacy `/relatorio` | `report` | Totals, language selection and mobile layout | None for this cutover |

Shared cutover checks: all 39 application routes and methods, 404 behavior, locale query before the HttpOnly cookie, shipped relative/static URLs, regular/demonstration CLI, unchanged workbook storage, read-only demo, and no external provider calls. The original browser's manual interstitial status field names disagree with the backend; the refactor must not change provider behavior or automate solving it. No standalone exported HTML report was found; the report is a page and HTTP JSON, while XLSX exports use OpenPyXL.
