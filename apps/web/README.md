# ProspectFlow web app

React/Vite owns route selection and workspace composition. The feature packages own the catalog and report views. To preview these migrated read-only pages against a disposable backend:

```sh
uv run --locked --no-dev prospectflow-demo
pnpm --filter @prospectflow/web dev
```

Use Vite's `/central` and `/relatorio` with `?lang=en` if desired. Production Flask still serves its current UI until all feature parity checks pass. The Vite preview does not switch the installed app or run any external providers.

Run `pnpm exec playwright test` for the React preview's catalog and report parity against the real Flask demo using fictional workbooks. The test starts both local servers itself.
