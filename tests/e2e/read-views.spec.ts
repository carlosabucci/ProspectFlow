import { expect, test } from '@playwright/test';

for (const width of [1280, 390, 320]) {
  test(`catalog and report keep their contracts at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto('/central');
    await expect(page.getByRole('heading', { name: 'Central de Leads' })).toBeVisible();
    await expect(page.locator('#tabela-wrap tbody tr')).toHaveCount(4);
    await expect(page.locator('#f-cidade option')).toHaveCount(3);
    await page.locator('#f-cidade').selectOption('Londrina');
    await page.getByRole('button', { name: 'Filtrar' }).click();
    await expect(page.locator('#tabela-wrap tbody tr')).toHaveCount(3);
    await page.getByRole('button', { name: 'Limpar' }).click();
    await expect(page.locator('#tabela-wrap tbody tr')).toHaveCount(4);
    await expect(page.locator('html')).toHaveAttribute('lang', 'pt-BR');
    const catalogX = (await page.getByRole('heading', { level: 1 }).boundingBox())?.x;
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
    if (folder && width === 390)
      await page.screenshot({ path: `${folder}/react-central-390.png`, fullPage: true });
    await page.getByRole('link', { name: 'English' }).click();
    await expect(page.getByRole('heading', { name: 'Lead catalog' })).toBeVisible();
    await expect(page.locator('#tabela-wrap tbody tr')).toHaveCount(4);
    await page.goto('/relatorio?lang=en');
    await expect(page.getByRole('heading', { name: 'Outreach report' })).toBeVisible();
    await expect(page.locator('#c-total')).toHaveText('0');
    await expect(page.locator('#report-empty')).toBeVisible();
    const reportX = (await page.getByRole('heading', { level: 1 }).boundingBox())?.x;
    expect(reportX).toBe(catalogX);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
      width,
    );
    if (folder && width === 390)
      await page.screenshot({ path: `${folder}/react-report-390.png`, fullPage: true });
  });
}
