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

test('the CRM hub owns all four views and keeps old entry links working', async ({ page }) => {
  const captures = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  await page.goto('/?tab=crm');
  const menu = page.getByRole('navigation', { name: 'Áreas do ProspectFlow' });
  await expect(menu.getByRole('link')).toHaveText(['Dashboard', 'Enviar', 'CRM']);
  const hub = page.getByRole('navigation', { name: 'Áreas do CRM' });
  const tabs = ['Funil', 'Planilhas', 'Central de Leads', 'Relatório de envios'];
  await expect(hub.getByRole('link')).toHaveText(tabs);
  const desktopBounds = await hub.boundingBox();
  expect(desktopBounds?.height ?? Infinity).toBeLessThanOrEqual(42);
  await expect(hub.getByRole('link', { name: 'Funil' })).toHaveAttribute('aria-current', 'page');
  await expect(page.locator('#crmStatTotal')).toHaveText('4');
  if (captures) await page.screenshot({ path: `${captures}/crm-hub-desktop.png` });
  await page.setViewportSize({ width: 320, height: 845 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  if (captures) await page.screenshot({ path: `${captures}/crm-hub-320.png`, fullPage: true });
  for (const [path, tab] of [
    ['/?tab=planilhas', 'Planilhas'],
    ['/central', 'Central de Leads'],
    ['/relatorio', 'Relatório de envios'],
  ] as const) {
    await page.goto(path);
    await expect(hub.getByRole('link', { name: tab })).toHaveAttribute('aria-current', 'page');
    await expect(menu.getByRole('link', { name: 'CRM' })).toHaveAttribute('aria-current', 'page');
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
  }
  await hub.getByRole('link', { name: 'Planilhas' }).click();
  await expect(page).toHaveURL(/tab=crm&section=planilhas/);
  await expect(page.getByText('demo-leads.xlsx', { exact: true })).toBeVisible();
  await page.goto('/?tab=enriquecimento');
  await expect(menu.getByRole('link', { name: 'Dashboard' })).toHaveAttribute(
    'aria-current',
    'page',
  );
  await expect(hub).toHaveCount(0);
});
