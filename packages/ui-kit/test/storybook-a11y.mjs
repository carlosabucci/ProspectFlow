import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { chromium } from '@playwright/test';
import axe from 'axe-core';

const root = resolve('storybook-static');
const types = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.woff2': 'font/woff2',
  '.svg': 'image/svg+xml',
};
const server = createServer(async (req, res) => {
  try {
    const path = resolve(root, `.${new URL(req.url ?? '/', 'http://localhost').pathname}`);
    if (!path.startsWith(`${root}${sep}`)) {
      res.writeHead(404).end();
      return;
    }
    res.setHeader('Content-Type', types[extname(path)] ?? 'application/octet-stream');
    const body = await readFile(path);
    res.end(body);
  } catch {
    res.writeHead(404).end();
  }
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));
let browser;
try {
  browser = await chromium.launch({ executablePath: process.env.PROSPECTFLOW_CHROME });
  const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
  const port = server.address().port;
  for (const story of ['light', 'dark']) {
    const response = await page.goto(
      `http://127.0.0.1:${port}/iframe.html?id=ui-kit-controls--${story}&viewMode=story`,
    );
    assert.equal(response.status(), 200);
    await page.getByRole('heading', { name: 'Workspace example' }).waitFor();
    await page.addScriptTag({ content: axe.source });
    const violations = await page.evaluate(
      async () => (await window.axe.run('#storybook-root')).violations,
    );
    assert.deepEqual(
      violations.map(({ id, nodes }) => ({ id, nodes: nodes.map(({ target }) => target) })),
      [],
      `${story} story accessibility`,
    );
    if (process.env.PROSPECTFLOW_STORY_SCREENSHOTS)
      await page.screenshot({
        path: `${process.env.PROSPECTFLOW_STORY_SCREENSHOTS}/storybook-${story}.png`,
      });
    console.log(`Storybook ${story}: no axe violations`);
  }
} finally {
  if (browser) await browser.close();
  server.close();
}
