import assert from 'node:assert';
import { criarCidade, aplicarAcao, lerCidade, importarSave } from './state.mjs';
const mem = new Map();
const storage = { get: async k => structuredClone(mem.get(k) ?? null),
                  put: async (k, v) => mem.set(k, structuredClone(v)) };

// save existente preservado
assert.deepEqual(await importarSave(storage, 'c1', { casas: 2 }, 2000), { ok: true, versao: 0, saldo: 2000 });
assert.equal((await importarSave(storage, 'c1', {}, 0)).erro, 'ja_existe');

// ação econômica uma única vez (idempotência PC/celular)
let r = await aplicarAcao(storage, 'c1', { key: 'coleta-1', baseVersao: 0, delta: 50 });
assert.deepEqual([r.ok, r.saldo, r.versao], [true, 2050, 1]);
r = await aplicarAcao(storage, 'c1', { key: 'coleta-1', baseVersao: 0, delta: 50 });
assert.deepEqual([r.ok, r.duplicada, r.saldo], [true, true, 2050]);

// gravação desatualizada rejeitada sem perder versão aceita
r = await aplicarAcao(storage, 'c1', { key: 'coleta-2', baseVersao: 0, delta: 50 });
assert.deepEqual([r.ok, r.erro, r.versaoAtual, r.saldo], [false, 'stale', 1, 2050]);

// outro aparelho retoma mesmo saldo + histórico desde cursor
const leitura = await lerCidade(storage, 'c1', 0);
assert.equal(leitura.saldo, 2050);
assert.equal(leitura.eventos.length, 1);
assert.deepEqual(leitura.snapshot, { casas: 2 });

// saldo nunca negativo
r = await aplicarAcao(storage, 'c1', { key: 'gasto-1', baseVersao: 1, delta: -99999 });
assert.equal(r.erro, 'saldo_insuficiente');
console.log('state.test.mjs OK');
