import { expect, test } from '@playwright/test';

test('the official wordmark and monogram load in the rail and favicon', async ({ page }) => {
  await page.goto('/?tab=enriquecimento');
  const wordmark = page.locator('.pf-brand-wordmark');
  const monogram = page.locator('.pf-brand-icon');
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  await expect(wordmark).toBeVisible();
  await expect(wordmark).toHaveJSProperty('naturalWidth', 936);
  if (folder)
    await page.screenshot({
      path: `${folder}/react-official-brand-expanded.png`,
      clip: { x: 0, y: 0, width: 540, height: 180 },
    });
  await page.locator('#workspace-rail-toggle').click();
  await expect(wordmark).toBeHidden();
  await expect(monogram).toBeVisible();
  await expect(monogram).toHaveJSProperty('naturalWidth', 128);
  const icon = page.locator('link[rel="icon"]');
  await expect(icon).toHaveAttribute('type', 'image/png');
  const href = await icon.getAttribute('href');
  const src = await monogram.getAttribute('src');
  expect(href).toBe(src);
  if (folder)
    await page.screenshot({
      path: `${folder}/react-official-brand-compact.png`,
      clip: { x: 0, y: 0, width: 225, height: 290 },
    });
});

test('the language pill keeps the current view and marks the active language', async ({ page }) => {
  await page.goto('/?tab=enriquecimento');
  const pt = page.getByRole('link', { name: 'Português do Brasil' });
  const en = page.getByRole('link', { name: 'English' });
  await expect(pt).toHaveAttribute('aria-current', 'true');
  await expect(pt.locator('svg')).toBeVisible();
  await en.click();
  await expect(page).toHaveURL(/tab=enriquecimento&lang=en/);
  await expect(en).toHaveAttribute('aria-current', 'true');
  await expect(page.getByRole('heading', { name: 'Lead enrichment' })).toBeVisible();
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) {
    await page
      .locator('.ui-rail-footer')
      .screenshot({ path: `${folder}/react-language-pill-expanded.png` });
    await page.locator('#workspace-rail-toggle').click();
    await page
      .locator('.ui-rail-footer')
      .screenshot({ path: `${folder}/react-language-pill-compact.png` });
  }
});
