import test from 'node:test';
import assert from 'node:assert/strict';
import { setImmediate as tick } from 'node:timers/promises';
import { renewalDelay, watchReport } from '../src/components/embedSession.js';

const config = { status: 'ready', report_id: 'one', embed_token: 'initial',
  embed_url: 'https://example.org/report', expiration: new Date(Date.now() + 3600000).toISOString() };

test('refreshes five minutes before expiration and rejects unusable configurations', () => {
  const now = Date.parse(config.expiration) - 3600000;
  assert.equal(renewalDelay(config, now), 3300000);
  for (const patch of [{expiration: 'invalid'}, {expiration: '2000-01-01'}, {embed_token: ''},
    {report_id: ''}, {status: 'fallback_ready'}, {embed_url: ''}]) {
    assert.equal(renewalDelay({...config, ...patch}, now), null);
  }
});

test('renews the active SDK report and falls back on provider failure', async () => {
  const seen = [];
  let refresh;
  const queue = [config, {...config, embed_token: 'fresh'}];
  watchReport({
    request: async () => { if (!queue.length) throw Error(); return queue.shift(); },
    ready: c => seen.push(c.embed_token),
    report: () => ({ setAccessToken: async t => seen.push(t) }),
    schedule: fn => { refresh = fn; },
    fallback: () => seen.push('fallback')
  });
  await tick();
  await refresh();
  await refresh();
  assert.deepEqual(seen, ['initial', 'fresh', 'fallback']);
});

test('unmount cancels pending requests and ignores late responses', async () => {
  let signal;
  let calls = 0;
  const stop = watchReport({request: async s => {signal = s; return config;},
    ready: () => calls++, fallback: () => calls++, schedule: () => calls++});
  stop();
  await tick();
  assert.ok(signal.aborted);
  assert.equal(calls, 0);
});
