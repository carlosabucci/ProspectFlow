import { expect, test } from '@playwright/test';

const emptyStream = (events: object[]) => ({
  contentType: 'text/event-stream',
  body: events.map((event) => `data: ${JSON.stringify(event)}\n\n`).join(''),
});

test('React outreach validates selections and preserves parameters without sending', async ({
  page,
}) => {
  await page.route('**/api/send/files', (route) =>
    route.fulfill({
      json: { files: [{ name: 'fictional.xlsx', path: 'fixtures/fictional.xlsx', dir: 'leads' }] },
    }),
  );
  await page.route('**/api/send/stream', (route) =>
    route.fulfill(
      emptyStream([
        { type: 'init', running: false, stats: { total: 0, emails: 0, whatsapp: 0, errors: 0 } },
      ]),
    ),
  );
  const sent: unknown[] = [];
  await page.route('**/api/send/start', (route) => {
    sent.push(route.request().postDataJSON());
    return route.fulfill({ status: 400, json: { error: 'Fixture: nothing was sent' } });
  });
  await page.goto('/?tab=enviar&lang=en');
  await expect(page.getByRole('heading', { name: 'Outreach', exact: true })).toBeVisible();
  await expect(page.getByRole('checkbox', { name: /fictional\.xlsx/ })).toBeChecked();
  const start = page.getByRole('button', { name: 'Start outreach', exact: true });
  await start.click();
  await expect(page.getByRole('alert')).toBeVisible();
  expect(sent).toHaveLength(0);
  await page.getByRole('switch', { name: 'Email', exact: true }).check();
  await page.getByRole('switch', { name: 'Auto conversation' }).check();
  await page.getByRole('textbox', { name: 'Ollama model' }).fill('fixture');
  await page.getByRole('textbox', { name: 'Email subject' }).fill(' Fixture subject ');
  await start.click();
  await expect(page.getByText('Fixture: nothing was sent')).toBeVisible();
  expect(sent).toEqual([
    {
      files: ['fixtures/fictional.xlsx'],
      channels: ['email'],
      project: 'xiiter',
      priorities: ['Alta', 'Media'],
      max_sends: 20,
      templates: { email_subject: 'Fixture subject', email_body: '', wpp_body: '' },
      auto_conversa: true,
      ac_modelo: 'fixture',
      ac_intervalo: 30,
      ac_pausa: 5,
    },
  ]);
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-outreach-1280.png` });
  await page.setViewportSize({ width: 390, height: 800 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test('React Auto Conversa reads synthetic settings and history, saves the same six fields and restores focus', async ({
  page,
}) => {
  const updates: unknown[] = [];
  await page.route('**/api/send/stream', (route) => route.fulfill({ status: 204 }));
  await page.route('**/api/autoconversa/status', (route) =>
    route.fulfill({
      json: {
        running: true,
        modelo: 'fixture',
        intervalo: 30,
        stats: { respondidos: 0, bots_ignorados: 0, sem_interesse: 0 },
      },
    }),
  );
  await page.route('**/api/autoconversa/stream', (route) =>
    route.fulfill(
      emptyStream([
        {
          type: 'init',
          running: true,
          stats: { respondidos: 2, bots_ignorados: 0, sem_interesse: 0 },
        },
        { type: 'log', level: 'success', msg: 'Fixture activity', ts: '12:00:00' },
      ]),
    ),
  );
  await page.route('**/api/autoconversa/config', (route) => {
    if (route.request().method() === 'POST') {
      updates.push(route.request().postDataJSON());
      return route.fulfill({ json: { ok: true } });
    }
    return route.fulfill({ json: { nome_agente: 'Demo agent', empresa: 'Demo company' } });
  });
  await page.route('**/api/autoconversa/historico', (route) =>
    route.fulfill({
      json: {
        total: 1,
        conversas: [
          { nome: 'Fixture lead', cidade: 'Fixture city', ultima_msg: 'Fixture message' },
        ],
      },
    }),
  );
  await page.goto('/?tab=enviar&lang=en');
  await expect(page.getByText('Fixture activity')).toBeVisible();
  const settings = page.getByRole('button', { name: /Agent settings/ });
  await settings.click();
  const dialog = page.getByRole('dialog', { name: /Agent settings/ });
  await expect(dialog.getByRole('button', { name: 'Close' })).toBeFocused();
  await expect(dialog.getByRole('textbox', { name: 'Agent name' })).toHaveValue('Demo agent');
  await dialog.getByRole('button', { name: 'Services', exact: true }).click();
  await expect(dialog.getByRole('button', { name: 'Services', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  );
  await expect(dialog.getByRole('textbox', { name: 'Agent name' })).toBeHidden();
  await dialog.getByRole('textbox', { name: 'Services offered' }).fill('Example service');
  const folder = process.env.PROSPECTFLOW_STORY_SCREENSHOTS;
  if (folder) await page.screenshot({ path: `${folder}/react-conversation-settings-1280.png` });
  await dialog.getByRole('button', { name: /Save/ }).click();
  await expect(dialog.getByRole('status')).toHaveText('Settings saved.');
  expect(updates).toEqual([
    {
      nome_agente: 'Demo agent',
      empresa: 'Demo company',
      objetivo: '',
      regras_extras: '',
      servicos: 'Example service',
      system_prompt_custom: '',
    },
  ]);
  await page.keyboard.press('Escape');
  await expect(settings).toBeFocused();
  const history = page.getByRole('button', { name: /View conversations/ });
  await history.click();
  const historyDialog = page.getByRole('dialog', { name: /Conversation history/ });
  await expect(historyDialog.getByText('Fixture lead')).toBeVisible();
  await historyDialog.getByRole('button', { name: 'Close' }).click();
  await expect(history).toBeFocused();
});

test('outreach and Auto Conversa show interruption without starting providers', async ({
  page,
}) => {
  await page.route('**/api/send/stream', (route) =>
    route.fulfill(emptyStream([{ type: 'init', running: false, interrupted: true }])),
  );
  await page.route('**/api/autoconversa/status', (route) =>
    route.fulfill({ json: { running: false, interrupted: true } }),
  );
  const starts: string[] = [];
  await page.route('**/api/**/start', (route) => {
    starts.push(route.request().url());
    return route.abort();
  });
  await page.goto('/?tab=enviar&lang=en');
  await expect(page.getByText('Interrupted', { exact: true })).toHaveCount(2);
  expect(starts).toEqual([]);
});
