# UI kit

Use `@prospectflow/ui-kit` for React primitives, feedback and layout. Import `@prospectflow/ui-kit/styles.css` once per app. The caller supplies all labels and content. The kit owns structure, focus defaults, typography and color tokens. It does not run jobs, translate product text or load lead data.

- `Button`, `Input`, `Select`, `Dialog`: native controls and dialogs.
- `DataTable`, `Toast`, `EmptyState`: common result and feedback patterns.
- `AppShell`, `PageHeader`: workspace rail and heading layouts.
- Set `data-ui-theme="dark"` on an ancestor to opt into the dark palette. Existing workspace defaults are unchanged.

Run `pnpm storybook` from the root. `pnpm build:storybook && pnpm test:storybook` checks the light and dark stories with axe in Chromium. Install the local Chromium with `pnpm exec playwright install chromium` or set `PROSPECTFLOW_CHROME` to an installed browser executable.
