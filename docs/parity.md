# Parity baseline

Observed using Python 3.10 and Flask 3.1.3 on Linux with an in-process client, temporary files and network calls blocked. Before the change, test discovery found no tests. The first slice added characterization before changing the runtime. The second slice moves workbook/CRM handling into modules. The redesign keeps the original application routes and data contracts while replacing the browser presentation.

| Contract | Evidence | Status |
| --- | --- | --- |
| Dashboard, catalogs and city query | `test_dashboard_and_catalog` | Verified offline |
| XLSX list, preview, content and not-found status | `test_export_listing_preview_and_download` | Verified offline |
| Endpoint names and URLs | `test_lead_and_crm_endpoints_keep_their_route_names` | Verified offline |
| Entire HTTP surface | `apps/api/tests/contract/fixtures/routes.json` and `apps/api/tests/contract/test_route_contract.py` freeze 39 application routes and their methods, including 404 fallbacks | Verified offline |
| Storage and HTTP dependency directions | `import-linter` and `apps/api/tests/unit/test_boundaries.py` | Verified by two import contracts and source check |
| CRM API: list, status update, read-back, invalid status | `test_crm_status_persists` | Verified offline |
| CRM state integrity | `apps/api/tests/integration/test_crm_storage.py` covers parallel saves, corrupt state and unavailable storage | Verified using synthetic local files |
| Local startup options | `apps/api/tests/unit/test_runtime.py` covers loopback, explicit LAN and port validation | Verified offline |
| Job request and startup contracts | `apps/api/tests/contract/test_job_contract.py` patches the worker threads and checks parameters and start guards | Verified without provider calls |
| Conversation settings and history | `apps/api/tests/integration/test_conversation_records.py` | Verified with temporary JSON |
| Default score | `test_default_lead_score` | Verified offline |
| Standalone proposal generator | `test_standalone_proposal_generator_is_removed` | Removed by request; routes return 404 |
| Demo allows only synthetic reads, not external jobs | `test_demo_cannot_dispatch_writes_or_live_integrations` | Verified offline |
| Browser: dashboard → Planilhas → preview | `python -m scripts.capture_demo` | Verified in Chromium with demo data |
| Browser CRM | `python -m scripts.check_browser` verifies lookup, filters, update and reload against the real Flask API and a synthetic workbook | Verified in Chromium |
| Live discovery, enrichment providers, Gmail, WhatsApp and LLMs | No provider calls made; changes there need dedicated fixtures and separate review | Not run |
| Browser workspace and locales | `scripts/check_browser.py` exercises seven views, PT and EN, at desktop and narrow widths | Verified in Chrome at 1280, 390 and 320 CSS px |
| Dashboard search settings, progress and trend | `tests/e2e/prospecting.spec.ts` intercepts the start request and supplies a fictional SSE stream | Verified UI contract, not live workers |
| Conversation settings and history; site analysis | `tests/e2e/delivery.spec.ts` and `tests/e2e/enrichment.spec.ts` intercept local requests and checks the payloads, dialog focus, and rendered results | Verified UI contract, no provider calls |
| Full and compact brand variants | `tests/e2e/brand.spec.ts` verifies image loading, favicon, keyboard toggle, navigation, persistence and 320 px fallback | Verified in Chrome |
| Package boundary | `scripts/check_package.py` installs both wheels and exercises the UI kit in a separate Flask app outside the source tree | Verified locally |
| Original SSE workers and Windows/macOS execution | Not run in the local review | Not run locally |

To reproduce: `python -m scripts.check`. Every extraction should preserve covered behavior and add characterization for the specific boundary it moves. Passing this suite does not certify untested parts of the product.

See the [React cutover matrix](react-parity.md) for packaged browser checks and remaining behavior gaps.
