# Parity baseline

Observed using Python 3.10 and Flask 3.1.3 on Linux with an in-process client, temporary files and network calls blocked. Before the change, test discovery found no tests. The first slice added characterization before changing the runtime. The second slice moves workbook/CRM handling into modules. The original routes and template remain in place.

| Contract | Evidence | Status |
| --- | --- | --- |
| Dashboard, catalogs and city query | `test_dashboard_and_catalog` | Verified offline |
| XLSX list, preview, content and not-found status | `test_export_listing_preview_and_download` | Verified offline |
| Endpoint names and URLs | `test_lead_and_crm_endpoints_keep_their_route_names` | Verified offline |
| Storage and HTTP dependency directions | `tests/test_boundaries.py` | Verified by source check |
| CRM API: list, status update, read-back, invalid status | `test_crm_status_persists` | Verified offline |
| CRM state integrity | `tests/test_crm_storage.py` covers parallel saves, corrupt state and unavailable storage | Verified using synthetic local files |
| Local startup options | `tests/test_runtime.py` covers loopback, explicit LAN and port validation | Verified offline |
| Default score | `test_default_lead_score` | Verified offline |
| Standalone proposal generator | `test_standalone_proposal_generator_is_removed` | Removed by request; routes return 404 |
| Demo allows only synthetic reads, not external jobs | `test_demo_cannot_dispatch_writes_or_live_integrations` | Verified offline |
| Browser: dashboard → Planilhas → preview | `python -m scripts.capture_demo` | Verified in Chromium with demo data |
| Browser CRM | `python -m scripts.check_browser` verifies lookup, filters, update and reload against the real Flask API and a synthetic workbook | Verified in Chromium |
| Live discovery, enrichment providers, Gmail, WhatsApp and LLMs | No provider calls made; changes there need dedicated fixtures and separate review | Not run |
| Original SSE workers, mobile and Windows/macOS execution | Not covered by the initial slice | Not run locally |

To reproduce: `python -m scripts.check`. Every extraction should preserve covered behavior and add characterization for the specific boundary it moves. Passing this suite does not certify untested parts of the product.
