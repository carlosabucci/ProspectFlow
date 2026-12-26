import { expect, test } from '@playwright/test';

test('dashboard cards reorder by pointer and keyboard and persist the chosen order', async ({
  page,
}) => {
  await page.route('**/api/stream', (route) => route.fulfill({ status: 204 }));
  await page.goto('/?tab=dashboard&lang=en');
  const first = page.locator('[data-widget-id="total"]');
  const group = first.locator('..');
  const from = await first.getByRole('button', { name: 'Move Total leads' }).boundingBox();
  const to = await group.locator('[data-widget-id="email"]').boundingBox();
  expect(from).not.toBeNull();
  expect(to).not.toBeNull();
  if (!from || !to) throw new Error('Missing drag targets');
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 });
  await page.mouse.up();
  await expect(group.locator('[data-widget-id]').first()).toHaveAttribute('data-widget-id', 'wpp');
  const handle = first.getByRole('button', { name: 'Move Total leads' });
  await handle.focus();
  await handle.press('Alt+ArrowLeft');
  await expect(group.locator('[data-widget-id]').nth(1)).toHaveAttribute('data-widget-id', 'total');
  await expect(handle).toBeFocused();
  await expect(group.getByRole('status')).toHaveText('Total leads moved to 2 of 4.');
  await page.reload();
  await expect(group.locator('[data-widget-id]').nth(1)).toHaveAttribute('data-widget-id', 'total');
  await page.setViewportSize({ width: 320, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});

test('dashboard date table counts only dated workbook records and distinguishes missing row totals', async ({
  page,
}) => {
  await page.route('**/api/stream', (route) => route.fulfill({ status: 204 }));
  await page.route('**/api/leads', (route) =>
    route.fulfill({
      json: {
        files: [
          { name: 'one.xlsx', date: '12/12/2026 12:00', rows: 10 },
          { name: 'two.xlsx', date: '12/12/2026 14:30', rows: 6 },
          { name: 'three.xlsx', date: '11/12/2026 08:00', rows: 4 },
          { name: 'invalid.xlsx', date: '31/02/2026 00:00', rows: 100 },
          { name: 'unknown.xlsx', date: '10/12/2026 08:00', rows: '—' },
        ],
      },
    }),
  );
  await page.goto('/?tab=dashboard&lang=en');
  const table = page.getByRole('table');
  await expect(table.getByRole('row')).toHaveCount(4);
  await expect(table.getByRole('row').nth(1)).toContainText('16');
  await expect(table.getByRole('row').nth(3)).toContainText('—');
  await expect(page.getByText(/Row count difference.*\+12/)).toBeVisible();
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder)
    await page.screenshot({ path: `${folder}/react-widget-dashboard-1280.png`, fullPage: true });
  await page.getByLabel('Filter by date').fill('2026-12-11');
  await expect(table.getByRole('row')).toHaveCount(2);
  await expect(table.getByRole('row').nth(1)).toContainText('Dec 11, 2026');
  await expect(page.getByText(/Row count difference/)).toBeHidden();
});
