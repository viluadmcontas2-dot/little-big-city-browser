import assert from 'node:assert/strict';
import { criarHandler } from './endpoint.mjs';
import worker from './worker.mjs';

assert.equal(typeof worker.fetch, 'function');
const data = new Map();
const handler = criarHandler({
  get: async key => data.get(key) ?? null,
  put: async (key, value) => { data.set(key, value); },
}, { token: 'only-for-test' });
const call = async (path, cookie = '', body) => handler(new Request('https://example.test' + path, {
  method: body ? 'POST' : 'GET',
  headers: { 'x-zero-token': 'only-for-test', 'x-zero-via': 'api', cookie, 'content-type': 'application/json' },
  body: body ? JSON.stringify(body) : undefined,
}));
const account = async () => {
  const response = await call('/conta', '', {});
  assert.equal(response.status, 201);
  return response.headers.get('set-cookie').split(';')[0];
};
const a = await account(), b = await account();
let response = await call('/cidade/unica/importar', a, { saldo: 2000, snapshot: { teste: true } });
assert.equal(response.status, 201);
assert.equal((await call('/cidade/unica', a)).status, 200);
assert.equal((await call('/cidade/unica', b)).status, 403);
assert.equal((await call('/cidade/unica/importar', b, { saldo: 0 })).status, 403);
response = await call('/cidade/unica/acao', a, { key: 'acao-1', baseVersao: 0, tipo: 'coletar-casa-popular' });
assert.equal((await response.json()).saldo, 2050);
response = await call('/cidade/unica/acao', a, { key: 'acao-1', baseVersao: 0, tipo: 'coletar-casa-popular' });
assert.equal((await response.json()).saldo, 2050);
assert.equal((await (await call('/cidade/unica', a)).json()).cidade.saldo, 2050);
const legacy = await handler(new Request('https://example.test/cidade/antiga/importar', {
  method: 'POST',
  headers: { 'x-zero-token': 'only-for-test', 'content-type': 'application/json' },
  body: JSON.stringify({ saldo: 1777, snapshot: { antigo: true } }),
}));
assert.equal(legacy.status, 201);
const attempts = await Promise.all([a, b].map(cookie => call('/cidade/antiga/reivindicar', cookie, {})));
assert.deepEqual(attempts.map(r => r.status), [403, 403]);
assert.equal((await call('/cidade/antiga', a)).status, 403);
assert.equal((await call('/cidade/antiga/importar', a, { saldo: 0 })).status, 403);
assert.equal(data.has('dono:antiga'), false);
console.log('auth.test.mjs OK');
