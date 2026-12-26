import { expect, test } from '@playwright/test';

const stats = (total: number) => ({
  total,
  wpp: Math.floor(total / 2),
  cnpj: 0,
  email: 0,
  insta: 0,
  sem_site: 0,
  social: 0,
  site: total,
});

test('React dashboard derives progress and trends only from synthetic events', async ({ page }) => {
  await page.route('**/api/stream', (route) =>
    route.fulfill({
      contentType: 'text/event-stream',
      body: [
        { type: 'init', running: true, stats: stats(0) },
        ...[2, 7, 8].map((sample) => ({ type: 'stats', data: stats(sample) })),
        { type: 'progress', data: { percent: 75, current: 3, total: 4, label: 'Fixture search' } },
        { type: 'log', level: 'success', msg: 'Fixture: 8 leads', ts: '16:00:00' },
      ]
        .map((event) => `data: ${JSON.stringify(event)}\n\n`)
        .join(''),
    }),
  );
  await page.goto('/?tab=dashboard&lang=en');
  await expect(page.locator('#s-total')).toHaveText('8');
  await expect(page.locator('#s-total-delta')).toHaveText('+8');
  await expect(page.locator('#s-wpp-delta')).toHaveText('+4');
  await expect(page.locator('#s-cnpj-delta')).toBeHidden();
  await expect(page.locator('#dashboard-leads-trend path.ui-series-line')).toHaveAttribute(
    'd',
    'M2.00 62.00 L107.33 47.00 L212.67 9.50 L318.00 2.00',
  );
  await expect(page.getByRole('progressbar', { name: 'Fixture search' })).toHaveAttribute(
    'aria-valuenow',
    '75',
  );
  await expect(page.getByText('Fixture: 8 leads', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Stop', exact: true })).toBeEnabled();
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-dashboard-1280.png` });
  await page.setViewportSize({ width: 390, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test('React dashboard preserves search defaults, confirmation and focus without running any providers', async ({
  page,
}) => {
  const requests: unknown[] = [];
  await page.route('**/api/stream', (route) => route.fulfill({ status: 204 }));
  await page.route('**/api/start', async (route) => {
    requests.push(route.request().postDataJSON());
    await route.fulfill({ status: 400, json: { error: 'Fixture: no providers contacted' } });
  });
  await page.route('**/api/data', (route) =>
    route.fulfill({
      json: {
        states_br: ['PR'],
        states_us: ['NY'],
        nichos_br: { Fixture: ['dentista'] },
        nichos_us: { Fixture: ['dentist'] },
        precos: {},
      },
    }),
  );
  await page.route('**/api/cities?*', (route) =>
    route.fulfill({ json: { cities: ['Fixture city'] } }),
  );
  await page.goto('/?tab=dashboard&lang=en');
  const opener = page.getByRole('button', { name: 'Start search', exact: true });
  await opener.click();
  await expect(page.getByText('Select at least one city.', { exact: true })).toBeVisible();
  await expect(page.locator('#prospecting-settings > summary')).toBeFocused();
  await page.getByRole('checkbox', { name: 'Fixture city' }).check();
  await page.getByRole('checkbox', { name: 'dentista' }).check();
  await expect(page.getByRole('switch', { name: 'Look up CNPJ', exact: false })).toBeChecked();
  await opener.click();
  const dialog = page.getByRole('dialog', { name: 'Start search?' });
  await expect(dialog.getByRole('button', { name: 'Cancel' })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
  expect(requests).toHaveLength(0);
  await opener.click();
  await dialog.getByRole('button', { name: 'Start search' }).click();
  await expect(page.getByText('Fixture: no providers contacted', { exact: true })).toBeVisible();
  expect(requests).toEqual([
    {
      cidades: ['Fixture city'],
      nichos: ['dentista'],
      max_leads: 30,
      auto_save: 5,
      cnpj: true,
      gerar_email: false,
      moeda: 'BRL',
      precos: { dentista: 2500 },
      retype: false,
      retype_prioridades: ['Alta'],
    },
  ]);
});
