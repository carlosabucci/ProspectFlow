# HTTP route coverage

`apps/api/tests/contract/fixtures/routes.json` fixes the 39 application rules and their methods. The generated API contract includes 40 explicit operations; `/api/autoconversa/config` has two. Flask's automatic `HEAD` and `OPTIONS` are part of route shape, not additional product operations. Static assets are checked with Chromium and the installed wheel.

| Route group | Behavior checked independently of live providers |
| --- | --- |
| `GET /`, `/central`, `/relatorio` | Page entry, React CRM aliases, assets, locale cookie and viewport widths: `test_parity`, `test_locales`, `tests/e2e/{crm,read-views,brand}.spec.ts`, `scripts.check_package` |
| `GET /api/data`, `/api/cities` | Catalog fields, available cities, unknown state: `test_parity` |
| `POST /api/start`, `/api/stop`; `GET /api/status`, `/api/stream` | Start payload with fake thread, idle controls, restart and SSE reconnect/disconnect: `test_job_contract`, `test_remaining_routes`, `test_read_views` |
| `GET /api/leads`, `/api/leads/preview/<filename>`, `/api/leads/download/<filename>` | Listing, preview, download, absent file and allowed workbook locations: `test_parity`, `test_workbook_access`, `tests/e2e/workbooks.spec.ts` |
| `GET /api/leads/central`, `/api/leads/filtros`, `/api/leads/historico` | Paginated local fixtures, facets and sent history: `test_read_views`, `test_remaining_routes`, `test_conversation_records` |
| `GET /api/crm`; `PATCH /api/crm/status` | Local CRM state, validation, durable notes, concurrent writes and corrupt state: `test_parity`, `test_crm_storage`, `tests/e2e/crm.spec.ts` |
| `POST /api/send/start`, `/api/send/stop`; `GET /api/send/files`, `/api/send/status`, `/api/send/stream`, `/api/send/relatorio` | Fake worker start, workbook scope, stop, restart, stream setup and synthetic report: `test_job_contract`, `test_remaining_routes`, `test_workbook_access`, `test_job_recovery`, `test_read_views`, `tests/e2e/{delivery,read-views}.spec.ts` |
| `POST /api/autoconversa/start`, `/api/autoconversa/stop`; `GET /api/autoconversa/status`, `/api/autoconversa/stream`, `/api/autoconversa/historico`; `GET/POST /api/autoconversa/config` | Fake worker, runtime guards, synthetic history and preferences, stop and stream disconnect: `test_job_contract`, `test_remaining_routes`, `test_conversation_records`, `test_read_views`, `tests/e2e/delivery.spec.ts` |
| `POST /api/enrich/{site,seo,redes,emails,telefone,cnpj,score,completo}` | Fake enrichment adapter for all eight remaining APIs; errors omit raw exception data: `test_remaining_routes`, `test_parity` |
| `GET /api/captcha/status`; `POST /api/captcha/resolvido` | Existing response and confirmation in an idle fixture without a challenge or worker: `test_remaining_routes`. No challenge solving or live provider automation is tested. |

Before the final offline checks, the untested handlers were the idle stop/status group, workbook facets and send listing, the manual confirmation routes, and most preserved enrichment provider dispatches. The fixture tests now invoke all product operations. That does not cover every valid/invalid payload or establish live-provider interoperability. The browser fixtures never run real discovery, Gmail, WhatsApp, or Ollama.

Import rules: the layer contract prevents dependencies back up the application stack and cross-imports between infrastructure and interfaces. The forbidden-import contract additionally protects application/domain from `core`, Flask, network and workbook adapters and runtime entrypoints. `core` remains a compatibility boundary; these rules do not make it fully layered. Ruff and mypy exclusions for pre-existing worker/provider files are documented in `pyproject.toml`.
