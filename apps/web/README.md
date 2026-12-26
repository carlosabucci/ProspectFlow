# ProspectFlow web app

React/Vite owns route selection and workspace composition. The feature packages own the catalog and report views. To preview these migrated read-only pages against a disposable backend:

```sh
uv run --locked --no-dev prospectflow-demo
pnpm --filter @prospectflow/web dev
```

Use Vite's `/central`, `/relatorio`, `/?tab=planilhas` and `/?tab=crm` with `?lang=en` if desired. Production Flask still serves its current UI until all feature parity checks pass. The Vite preview does not switch the installed app or run any external providers.

Run `pnpm exec playwright test` for the React preview's catalog, report, workbook and CRM parity against a Flask fixture using a fictional workbook. The test starts both local servers itself. Only the temporary CRM file is writable; the fixture does not start live jobs.
