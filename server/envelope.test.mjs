// Envelope: hash canônico, tamper/schema/tipos rejeitados, backup/recuperação.
import assert from 'node:assert';
import { criarEnvelope, validarEnvelope, gravarEnvelope, lerEnvelope, SCHEMA, VERSAO }
  from './envelope.mjs';

const mem = new Map();
const storage = { get: async k => structuredClone(mem.get(k) ?? null),
                  put: async (k, v) => mem.set(k, structuredClone(v)) };

// Hash canônico estável: ordem de chaves não muda o hash.
const a = criarEnvelope({ saldo: 2000, versao: 0, casas: { b: 2, a: 1 } });
const b = criarEnvelope({ casas: { a: 1, b: 2 }, versao: 0, saldo: 2000 });
assert.equal(a.schema, SCHEMA);
assert.equal(a.versao, VERSAO);
assert.match(a.hash, /^[0-9a-f]{64}$/);
assert.equal(a.hash, b.hash);
assert.equal(validarEnvelope(a), a);

// Tamper: mexer no estado, no hash ou injetar campo quebra a validação.
assert.throws(() => validarEnvelope({ ...a, estado: { ...a.estado, saldo: 9999 } }), /hash/);
assert.throws(() => validarEnvelope({ ...a, hash: '0'.repeat(64) }), /hash/);
assert.throws(() => validarEnvelope({ ...a, extra: 1 }), /desconhecido/);

// Schema/versao errados rejeitados mesmo com hash recalculado à mão não passa.
assert.throws(() => validarEnvelope({ ...a, schema: 'outro/envelope' }), /schema/);
assert.throws(() => validarEnvelope({ ...a, versao: VERSAO + 1 }), /versao/);
assert.throws(() => validarEnvelope({ ...a, versao: null }), /versao/);
assert.throws(() => validarEnvelope(null), /objeto/);

// Infinity/NaN em qualquer número e null em campo numérico: rejeitados na
// criação e na validação (JSON transformaria Infinity em null em silêncio).
for (const estado of [{ saldo: Infinity }, { saldo: NaN }, { saldo: null },
                      { versao: '0', saldo: 1 }, { aninhado: { energia: Infinity } }])
  assert.throws(() => criarEnvelope(estado), /numérico|finito/);
assert.throws(() => validarEnvelope({ ...a, estado: { saldo: Infinity } }), /numérico|finito/);
assert.throws(() => criarEnvelope({ saldo: 1 }, { anterior: 'xyz' }), /anterior/);

// Backup/recuperação: gravar v2 guarda v1 em `<chave>:anterior` e encadeia.
const e1 = await gravarEnvelope(storage, 'cidade', { versao: 0, saldo: 2000 });
assert.equal(mem.has('cidade:anterior'), false);
const e2 = await gravarEnvelope(storage, 'cidade', { versao: 1, saldo: 2050 });
assert.equal(e2.anterior, e1.hash);
assert.deepEqual(mem.get('cidade:anterior'), e1);
let lido = await lerEnvelope(storage, 'cidade');
assert.deepEqual([lido.recuperado, lido.envelope.hash], [false, e2.hash]);

// Atual corrompido (tamper direto no storage) -> recupera a revisão anterior.
mem.set('cidade', { ...e2, estado: { versao: 1, saldo: 999999 } });
lido = await lerEnvelope(storage, 'cidade');
assert.deepEqual([lido.recuperado, lido.envelope.hash, lido.envelope.estado.saldo],
                 [true, e1.hash, 2000]);

// Gravar sobre atual corrompido não destrói o backup íntegro.
const e3 = await gravarEnvelope(storage, 'cidade', { versao: 2, saldo: 2100 });
assert.equal(e3.anterior, e1.hash);
assert.deepEqual(mem.get('cidade:anterior'), e1);

// Sem backup íntegro, corrupção lança em vez de devolver estado não verificado.
mem.set('solo', { ...e1, estado: { versao: 0, saldo: -1 } });
await assert.rejects(() => lerEnvelope(storage, 'solo'), /hash/);
assert.equal(await lerEnvelope(storage, 'inexistente'), null);

console.log('envelope.test.mjs OK');
