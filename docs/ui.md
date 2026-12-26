# UI development

The seven views share the React shell and `packages/ui-kit` components. Product controls and queries belong in `packages/features`. Compose routes in `apps/web`. Add visible labels, preserve keyboard focus in dialogs, and add keys to both catalogs in `packages/i18n/src/locales/`.

The official wordmark and monogram ship locally. The compact sidebar uses the monogram; the narrow header uses the same monogram. Geist and Playfair Display are bundled locally with their OFL texts. The dashboard charts show observations from the current session; workbook counts use file modification dates.

1. Run `pnpm check:ui` and `pnpm exec playwright test`. The E2E tests use Flask's bundled UI and disposable data, not live providers.
2. After changing frontend sources, run `pnpm web:bundle`. CI uses `pnpm web:bundle:check` to detect a stale or incomplete checked-in build.
3. Run `uv run --locked python -m scripts.check_browser --output .visual-review/browser` for read-only captures at 1280, 390 and 320 pixels. Check focus, contrast and the document bounds by hand; table regions can scroll without making the page scroll sideways.
4. Refresh synthetic README previews with `uv run --locked python -m scripts.capture_demo` (Chromium and FFmpeg required). The browser is restricted to GET requests to the local demo.
