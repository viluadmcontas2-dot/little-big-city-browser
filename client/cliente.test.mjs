import assert from 'node:assert';
import { criarHandler, servirHttp } from '../server/endpoint.mjs';
import { criarCliente } from './cliente.mjs';
const raw = new Map();
const { server, url } = await servirHttp(criarHandler(
  { get: k => raw.get(k) ?? null, put: (k, v) => raw.set(k, v) }, { token: 'descartavel' }));
const mem = () => { const m = new Map(); return { getItem: k => m.get(k) ?? null, setItem: (k, v) => m.set(k, v) }; };
const payloads = [];
const espiao = async (u, o) => { if (o?.body) payloads.push(JSON.parse(o.body)); return fetch(u, o); };
try {
  await fetch(url + '/cidade/teste/importar', { method: 'POST',
    headers: { 'content-type': 'application/json', 'x-zero-token': 'descartavel' },
    body: JSON.stringify({ snapshot: { origem: 'descartavel' }, saldo: 2000 }) });
  const pc = criarCliente({ base: url, cidade: 'teste', token: 'descartavel', storage: mem(), fetchFn: espiao });
  const cel = criarCliente({ base: url, cidade: 'teste', token: 'descartavel', storage: mem(), fetchFn: espiao });
  await pc.sincronizar(); await cel.sincronizar();
  assert.deepEqual([pc.estado.saldo, cel.estado.saldo], [2000, 2000]);
  await pc.intencao('coletar-casa-popular');           // PC coleta: servidor decide +50
  assert.equal(pc.estado.saldo, 2050);
  await cel.intencao('coletar-casa-popular');          // celular stale -> 412 -> relê -> aplica
  assert.deepEqual([cel.estado.saldo, cel.estado.versao], [2100, 2]);
  await pc.sincronizar();
  assert.deepEqual([pc.estado.saldo, pc.estado.versao], [2100, 2]); // mesmo estado
  assert.ok(payloads.every(p => !('saldo' in p) && !('delta' in p))); // intenção, nunca saldo
  // Offline: outbox persiste e flush posterior aplica uma vez.
  const off = criarCliente({ base: url, cidade: 'teste', token: 'descartavel', storage: mem(),
    fetchFn: async (u, o) => { if (o?.method === 'POST') throw new Error('offline'); return fetch(u, o); } });
  await off.sincronizar(); await off.intencao('coletar-casa-popular');
  assert.equal(off.pendentes, 1);
  console.log('cliente.test.mjs OK PC/celular mesmo estado/intenção/outbox offline');
} finally { server.close(); }
