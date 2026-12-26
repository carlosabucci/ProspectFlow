import { expect, test } from '@playwright/test';

test('React workbooks preview, return focus and download the synthetic XLSX', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto('/?tab=planilhas');
  await expect(page.getByRole('heading', { name: 'Planilhas Geradas' })).toBeVisible();
  const opener = page.getByRole('button', { name: 'Visualizar' });
  await opener.click();
  const dialog = page.getByRole('dialog', { name: 'demo-leads.xlsx' });
  await expect(dialog.getByRole('row')).toHaveCount(5);
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-workbooks-390.png` });
  await page.keyboard.press('Escape');
  await expect(opener).toBeFocused();
  const download = page.waitForEvent('download');
  await page.getByRole('link', { name: 'Baixar' }).click();
  expect((await download).suggestedFilename()).toBe('demo-leads.xlsx');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});
