# Generated API client

`api` uses relative URLs so the same client works behind Vite's local proxy and under Flask. `components`, `operations`, and `paths` are generated from the shared OpenAPI definition. Edit the contract and run `pnpm --filter @prospectflow/api-client generate`; the test fails on stale generated code or route drift.
