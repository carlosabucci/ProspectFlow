# Parity baseline

Observed using Python 3.10 and Flask 3.1.3 on Linux with an in-process client, temporary files and network calls blocked. Before the change, test discovery found no tests. This branch adds characterization without changing `server.py`, `core/`, or the existing template.

| Contract | Evidence | Status |
| --- | --- | --- |
| Dashboard, catalogs and city query | `test_dashboard_and_catalog` | Verified offline |
| XLSX list, preview, content and not-found status | `test_export_listing_preview_and_download` | Verified offline |
| CRM API: list, status update, read-back, invalid status | `test_crm_status_persists` | Verified offline |
| Default score and price catalog | `test_score_and_proposal_catalog` | Verified offline |
| Demo allows only synthetic reads, not external jobs | `test_demo_cannot_dispatch_writes_or_live_integrations` | Verified offline |
| Browser: dashboard → Planilhas → preview | `python -m scripts.capture_demo` | Verified in Chromium with demo data |
| Browser CRM | `python -m scripts.check_browser` verifies lookup, filters, update and reload against the real Flask API and a synthetic workbook | Verified in Chromium |
| Live discovery, enrichment providers, Gmail, WhatsApp and LLMs | No provider calls made; changes there need dedicated fixtures and separate review | Not run |
| Proposal preview, service selections, and prices | `tests/test_proposal.py` and `python -m scripts.check_browser` verify exact totals and validation | Verified offline and in Chromium |
| Original SSE workers and Windows/macOS browser execution | Not covered by these checks | Not run locally |

To reproduce: `python -m scripts.check`. Every extraction should preserve covered behavior and add characterization for the specific boundary it moves. Passing this suite does not certify untested parts of the product.
