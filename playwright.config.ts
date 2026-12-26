import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  timeout: 20_000,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:5175',
    browserName: 'chromium',
    launchOptions: { executablePath: process.env.PROSPECTFLOW_CHROME },
    viewport: { width: 1280, height: 800 },
  },
  webServer: [
    {
      command: 'uv run --locked --no-dev python -m scripts.serve_react_fixture',
      url: 'http://127.0.0.1:5050/api/leads/central',
      reuseExistingServer: false,
    },
    {
      command: 'pnpm --filter @prospectflow/web dev --port 5175 --strictPort',
      env: { VITE_PROSPECTFLOW_DEMO: 'false' },
      url: 'http://127.0.0.1:5175/central',
      reuseExistingServer: false,
    },
  ],
});
