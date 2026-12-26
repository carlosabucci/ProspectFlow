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
  await page.goto('/?tab=enriquecimento');
  await expect(en).toHaveAttribute('aria-current', 'true');
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  const switcher = page.locator('.locale-switcher');
  if (folder) await switcher.screenshot({ path: `${folder}/react-flag-pill-expanded.png` });
  await page.locator('#workspace-rail-toggle').click();
  await expect(en.locator('.locale-label')).toBeHidden();
  await expect(pt.locator('.locale-flag')).toBeVisible();
  await expect(en.locator('.locale-flag')).toBeVisible();
  if (folder) await switcher.screenshot({ path: `${folder}/react-flag-pill-compact.png` });
  await pt.click();
  await expect(pt).toHaveAttribute('aria-current', 'true');
  await page.setViewportSize({ width: 320, height: 800 });
  await expect(page.locator('.pf-brand-wordmark')).toBeHidden();
  await expect(page.locator('.pf-brand-icon')).toBeVisible();
  await expect(pt.locator('.locale-label')).toBeVisible();
  await expect(en.locator('.locale-label')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  if (folder)
    await page.screenshot({
      path: `${folder}/react-monogram-320.png`,
      clip: { x: 0, y: 0, width: 320, height: 212 },
    });
});
