import assert from 'node:assert';
import { criarHandler, servirHttp } from './endpoint.mjs';

const raw = new Map();
const rawStorage = { get: k => raw.get(k) ?? null, put: (k, v) => raw.set(k, v) };
const { server, url } = await servirHttp(criarHandler(rawStorage, { token: 'descartavel' }));
const H = { 'content-type': 'application/json', 'x-zero-token': 'descartavel' };
const pc = (p, o = {}) => fetch(url + p, { headers: H, ...o });
const celular = pc; // segundo cliente HTTP, mesma cidade canônica
const post = (c, p, corpo) => c(p, { method: 'POST', body: JSON.stringify(corpo) });

try {
  assert.equal((await fetch(url + '/cidade/teste')).status, 401); // sem token
  let r = await post(pc, '/cidade/teste/importar', { snapshot: { origem: 'save-descartavel' }, saldo: 2000 });
  assert.equal(r.status, 201);
  r = await post(celular, '/cidade/teste/importar', { snapshot: {}, saldo: 0 });
  assert.equal(r.status, 409); // não destrói save existente

  // Coleta no PC, retry idempotente no celular: +50 uma vez só.
  r = await post(pc, '/cidade/teste/acao', { key: 'coleta-1', baseVersao: 0, tipo: 'coletar-casa-popular' });
  assert.deepEqual([(await r.json()).saldo, r.status], [2050, 200]);
  r = await post(celular, '/cidade/teste/acao', { key: 'coleta-1', baseVersao: 0, tipo: 'coletar-casa-popular' });
  const dup = await r.json(); assert.equal(dup.duplicada, true); assert.equal(dup.saldo, 2050);

  // Stale do celular rejeitado 412 sem mutar; relê e aplica.
  r = await post(celular, '/cidade/teste/acao', { key: 'coleta-2', baseVersao: 0, tipo: 'coletar-casa-popular' });
  assert.equal(r.status, 412);
  let cidade = (await (await celular('/cidade/teste')).json()).cidade;
  assert.deepEqual([cidade.saldo, cidade.versao], [2050, 1]);
  r = await post(celular, '/cidade/teste/acao', { key: 'coleta-2', baseVersao: cidade.versao, tipo: 'coletar-casa-popular' });
  assert.equal((await r.json()).saldo, 2100);
  // Cliente mandando saldo/delta é recusado sem mutar.
  r = await post(pc, '/cidade/teste/acao', { key: 'trapaca', baseVersao: 2, saldo: 999999 });
  assert.equal(r.status, 422);

  // Corrida real dois clientes mesma base: um vence, outro 412.
  cidade = (await (await pc('/cidade/teste')).json()).cidade;
  const [a, b] = await Promise.all([
    post(pc, '/cidade/teste/acao', { key: 'corrida-pc', baseVersao: cidade.versao, tipo: 'coletar-casa-popular' }),
    post(celular, '/cidade/teste/acao', { key: 'corrida-cel', baseVersao: cidade.versao, tipo: 'coletar-casa-popular' }),
  ]);
  assert.deepEqual([a.status, b.status].sort(), [200, 412]);

  // Recuperação: corrompe revisão atual no raw, leitura volta ao backup íntegro.
  const antes = (await (await pc('/cidade/teste')).json()).cidade;
  raw.set('cidade:teste', { schema: 'zero-big-city/envelope', versao: 1, hash: '0'.repeat(64), estado: { saldo: 999999, versao: 99 } });
  cidade = (await (await celular('/cidade/teste')).json()).cidade;
  assert.equal(cidade.saldo, antes.saldo - 50); // backup = revisão anterior
  assert.ok(cidade.eventos.length >= 2);
  console.log('endpoint.test.mjs OK dois clientes HTTP/idempotência/stale/corrida/recuperação');
} finally { server.close(); }
