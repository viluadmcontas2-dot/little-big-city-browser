// Contrato dois clientes (PC + celular) sobre o mesmo estado canônico.
import assert from 'node:assert';
import { aplicarAcao, lerCidade, importarSave } from './state.mjs';
const mem = new Map();
const storage = { get: async k => structuredClone(mem.get(k) ?? null),
                  put: async (k, v) => mem.set(k, structuredClone(v)) };
await importarSave(storage, 'cidade', { casas: 2 }, 2000);
// PC e celular leem a mesma versão/saldo
const pc = await lerCidade(storage, 'cidade'), cel = await lerCidade(storage, 'cidade');
assert.deepEqual([pc.versao, pc.saldo], [cel.versao, cel.saldo]);
// PC coleta; celular repete a mesma key (retry) -> uma vez só
let r = await aplicarAcao(storage, 'cidade', { key: 'coleta-x', baseVersao: pc.versao, delta: 50 });
assert.deepEqual([r.ok, r.duplicada, r.saldo], [true, false, 2050]);
r = await aplicarAcao(storage, 'cidade', { key: 'coleta-x', baseVersao: cel.versao, delta: 50 });
assert.deepEqual([r.ok, r.duplicada, r.saldo], [true, true, 2050]);
// celular com base velha e key nova -> stale, versão aceita preservada
r = await aplicarAcao(storage, 'cidade', { key: 'coleta-y', baseVersao: cel.versao, delta: 50 });
assert.deepEqual([r.ok, r.erro, r.saldo], [false, 'stale', 2050]);
// celular relê, aplica sobre versão atual; PC retoma mesmo saldo/eventos
const cel2 = await lerCidade(storage, 'cidade', cel.versao);
assert.equal(cel2.eventos.length, 1);
r = await aplicarAcao(storage, 'cidade', { key: 'coleta-y', baseVersao: cel2.versao, delta: 50 });
assert.deepEqual([r.ok, r.saldo, r.versao], [true, 2100, 2]);
const pc2 = await lerCidade(storage, 'cidade', 0);
assert.deepEqual([pc2.saldo, pc2.versao, pc2.eventos.length], [2100, 2, 2]);
// entradas inválidas não mutam
for (const delta of [Infinity, NaN, null, 1.5]) {
  await assert.rejects(() => aplicarAcao(storage, 'cidade', { key: 'bad', baseVersao: 2, delta }));
}
assert.equal((await lerCidade(storage, 'cidade')).saldo, 2100);
console.log('contract.test.mjs OK');
