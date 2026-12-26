import assert from 'node:assert/strict';
import { test } from 'node:test';
import { catalogs, parseLocale, translate, translateExisting } from '../src/catalog.ts';

test('every supported locale has exactly the same nonempty keys', () => {
  assert.deepEqual(Object.keys(catalogs.en).sort(), Object.keys(catalogs['pt-BR']).sort());
  assert.ok(Object.values(catalogs.en).every((value) => value.trim().length > 0));
  assert.ok(Object.values(catalogs['pt-BR']).every((value) => value.trim().length > 0));
});

test('supports only the two existing locales and preserves legacy text fallback', () => {
  assert.equal(parseLocale('PT-br'), 'pt-BR');
  assert.equal(parseLocale('en-US'), undefined);
  assert.equal(parseLocale('es-ES'), undefined);
  assert.equal(translate('en', 'Proposta enviada'), 'Proposal sent');
  assert.equal(translateExisting('en', 'Empresa Teste'), 'Empresa Teste');
});
