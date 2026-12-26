import { expect, test } from '@playwright/test';

test('React enrichment validates, submits the same six payloads and displays API results', async ({
  page,
}) => {
  const checks = [
    ['site', 'URL do site', ' https://example.invalid ', { url: 'https://example.invalid' }],
    ['seo', 'URL para analisar SEO', 'https://example.invalid', { url: 'https://example.invalid' }],
    ['telefone', 'Telefone', '0000', { telefone: '0000' }],
    ['cnpj', 'CNPJ', '0000', { cnpj: '0000' }],
    [
      'redes',
      'Nome da empresa',
      'Fictional Company',
      { nome: 'Fictional Company', site: 'https://example.invalid' },
    ],
    ['emails', 'Domínio para buscar emails', 'example.invalid', { dominio: 'example.invalid' }],
  ] as const;
  const requests: string[] = [];
  await page.setViewportSize({ width: 390, height: 800 });
  await page.route('**/api/enrich/*', async (route) => {
    const name = new URL(route.request().url()).pathname.split('/').at(-1);
    const match = checks.find(([endpoint]) => endpoint === name);
    if (!match) return route.abort();
    requests.push(match[0]);
    expect(route.request().method()).toBe('POST');
    expect(route.request().postDataJSON()).toEqual(match[3]);
    if (name === 'telefone' || name === 'emails' || name === 'cnpj') {
      return route.fulfill({ status: 400, json: { erro: 'Synthetic validation error' } });
    }
    if (name === 'seo') return route.abort();
    return route.fulfill({ json: { title: 'Fixture page' } });
  });
  await page.goto('/?tab=enriquecimento');
  await expect(page.getByRole('heading', { name: 'Enriquecimento de Leads' })).toBeVisible();
  const url = page.getByRole('textbox', { name: 'URL do site', exact: true });
  await page.getByRole('button', { name: 'Analisar', exact: true }).click();
  await expect(url).toBeFocused();
  await expect(page.getByText('Informe a URL do site.')).toBeVisible();
  expect(requests).toHaveLength(0);

  for (const [endpoint, label, value] of checks) {
    const field = page.getByRole('textbox', { name: label, exact: true });
    if (endpoint === 'redes')
      await page.getByRole('textbox', { name: 'Site (opcional)' }).fill('https://example.invalid');
    await field.fill(value);
    await field.press('Enter');
    const output = page.getByRole('region').filter({ has: field }).getByRole('status');
    const text =
      endpoint === 'seo'
        ? 'Não foi possível consultar os dados.'
        : ['telefone', 'emails', 'cnpj'].includes(endpoint)
          ? 'Synthetic validation error'
          : 'Fixture page';
    await expect(output).toContainText(text);
  }
  expect(requests).toEqual(checks.map(([endpoint]) => endpoint));
  await url.scrollIntoViewIfNeeded();
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-enrichment-390.png` });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});
