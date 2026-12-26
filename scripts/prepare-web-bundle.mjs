import { mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import assert from 'node:assert/strict';

const source = fileURLToPath(new URL('../apps/web/dist/', import.meta.url));
const target = fileURLToPath(new URL('../apps/api/src/prospectflow/static/web/', import.meta.url));

async function bundle(path, subpath = '') {
  const files = new Map();
  const entries = await readdir(join(path, subpath), { withFileTypes: true });
  for (const entry of entries) {
    const relative = `${subpath}${entry.name}`;
    if (entry.isDirectory()) {
      for (const [name, file] of await bundle(path, `${relative}/`)) files.set(name, file);
    } else {
      assert.ok(entry.isFile(), `Unexpected bundle entry: ${relative}`);
      files.set(relative, await readFile(join(path, relative)));
    }
  }
  return files;
}

const built = await bundle(source);
for (const file of ['geist-OFL.txt', 'playfair-display-OFL.txt']) {
  built.set(
    `licenses/${file}`,
    await readFile(new URL(`../packages/ui-kit/src/tokens/${file}`, import.meta.url)),
  );
}
assert.ok(built.has('index.html') && built.size >= 3, 'Incomplete Vite output');
assert.match(built.get('index.html').toString(), /src="\/static\/web\/assets\/.+\.js"/);
if (process.argv.includes('--write')) {
  await rm(target, { recursive: true, force: true });
  for (const [name, file] of built) {
    const path = join(target, name);
    await mkdir(dirname(path), { recursive: true });
    await writeFile(path, file);
  }
} else {
  const checkedIn = await bundle(target);
  assert.deepEqual([...built.keys()].sort(), [...checkedIn.keys()].sort(), 'Run pnpm web:bundle');
  for (const [name, file] of built) {
    assert.ok(file.equals(checkedIn.get(name)), `${name} changed. Run pnpm web:bundle`);
  }
}
console.log(`Checked ${built.size} bundled web files`);
