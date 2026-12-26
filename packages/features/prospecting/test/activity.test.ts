import assert from 'node:assert/strict';
import { test } from 'node:test';
import { emptySnapshot, readEvent, series } from '../src/activity.ts';

const values = (total: number) => ({
  total,
  wpp: 0,
  cnpj: 0,
  email: 0,
  insta: 0,
  sem_site: 0,
  social: 0,
  site: 0,
});

test('charts only contain samples observed since the confirmed baseline', () => {
  const initial = readEvent(emptySnapshot, { type: 'init', stats: values(0), running: true });
  assert.equal(series(initial.history.total ?? []), undefined);
  const snapshot = [2, 7, 8, 8].reduce(
    (state, total) => readEvent(state, { type: 'stats', data: values(total) }),
    initial,
  );
  assert.equal(snapshot.baseline?.total, 0);
  assert.equal(snapshot.values?.total, 8);
  assert.equal(
    series(snapshot.history.total ?? [])?.line,
    'M2.00 62.00 L107.33 47.00 L212.67 9.50 L318.00 2.00',
  );
  assert.equal(readEvent(snapshot, { type: 'stats', data: values(-3) }), snapshot);
  const reconnect = readEvent(snapshot, { type: 'init', stats: values(8), running: true });
  assert.deepEqual(reconnect.history.total, [8]);
  assert.equal(reconnect.baseline?.total, 8);
});

test('warnings survive subsequent info updates, unknown events never change state', () => {
  const running = readEvent(emptySnapshot, { type: 'running', data: true });
  const percent = readEvent(running, { type: 'progress', data: { percent: 75, label: 'Fixture' } });
  assert.equal(percent.progress?.percent, 75);
  const warning = readEvent(percent, { type: 'log', msg: 'Fixture warning', level: 'warn' });
  assert.equal(readEvent(warning, { type: 'log', msg: 'Fixture info', level: 'info' }), warning);
  assert.equal(readEvent(warning, { type: 'ping' }), warning);
  assert.equal(readEvent(warning, { type: 'running', data: false }).progress, undefined);
});
