import { expect, test } from '@playwright/test';

test('React CRM filters, saves a stage and returns focus against temporary local JSON', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto('/?tab=crm');
  await expect(page.getByRole('heading', { name: 'CRM de leads' })).toBeVisible();
  await expect(page.locator('#crmStatTotal')).toHaveText('4');
  await page.locator('#crmSearch').fill('Estúdio Nuvem');
  const card = page.getByRole('button', { name: /Estúdio Nuvem/ });
  await expect(page.locator('.crm-card')).toHaveCount(1);
  await card.click();
  const dialog = page.getByRole('dialog', { name: 'Estúdio Nuvem' });
  await dialog.locator('#crmLeadStatus').selectOption('interessado');
  await dialog.locator('#crmLeadNota').fill('Nota de teste');
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-crm-390.png` });
  await dialog.getByRole('button', { name: 'Salvar' }).click();
  const moved = page
    .locator('[data-status=interessado]')
    .getByRole('button', { name: /Estúdio Nuvem/ });
  await expect(moved).toContainText('Nota de teste');
  await expect(moved).toBeFocused();
  await page.reload();
  await expect(moved).toContainText('Nota de teste');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});
