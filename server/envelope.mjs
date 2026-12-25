// ZERO BIG CITY envelope Ponytail: schema versionado + hash SHA-256 canônico
// + backup da revisão anterior. Sem dependência (node:crypto); storage
// injetado get/put síncrono ou async, valor objeto ou string JSON.
// shortcut: 1 nível de backup (`<chave>:anterior`); histórico completo só
// se um dia houver necessidade provada de rollback além da revisão anterior.
import { createHash, timingSafeEqual } from 'node:crypto';

export const SCHEMA = 'zero-big-city/envelope';
export const VERSAO = 1;
// Campos numéricos conhecidos do estado (cidade de state.mjs): null/Infinity/
// NaN/string neles é corrupção, não valor. Extensível via { numericos }.
const NUMERICOS = ['versao', 'saldo'];
const HEX64 = /^[0-9a-f]{64}$/;

// JSON canônico estável: chaves ordenadas recursivamente, arrays na ordem.
// Rejeita o que JSON perderia/alteraria em silêncio: Infinity/NaN (virariam
// null), undefined, função, bigint, objeto não-plano e ciclo.
function canonico(v, numericos, vistos = new Set()) {
  if (v === null || typeof v === 'boolean' || typeof v === 'string')
    return JSON.stringify(v);
  if (typeof v === 'number') {
    if (!Number.isFinite(v)) throw new Error('número não finito no estado');
    return JSON.stringify(v);
  }
  if (typeof v !== 'object') throw new Error(`tipo inválido no estado: ${typeof v}`);
  if (vistos.has(v)) throw new Error('ciclo no estado');
  vistos.add(v);
  try {
    if (Array.isArray(v))
      return `[${v.map(x => canonico(x, numericos, vistos)).join(',')}]`;
    const proto = Object.getPrototypeOf(v);
    if (proto !== Object.prototype && proto !== null)
      throw new Error('estado só aceita objeto plano');
    return `{${Object.keys(v).sort().map(k => {
      if (numericos.has(k) && (typeof v[k] !== 'number' || !Number.isFinite(v[k])))
        throw new Error(`campo numérico inválido: ${k}`);
      return `${JSON.stringify(k)}:${canonico(v[k], numericos, vistos)}`;
    }).join(',')}}`;
  } finally { vistos.delete(v); }
}

function hashDe({ schema, versao, estado, anterior }, numericos) {
  const corpo = { schema, versao, estado, ...(anterior ? { anterior } : {}) };
  return createHash('sha256').update(canonico(corpo, numericos)).digest('hex');
}

export function criarEnvelope(estado, { anterior = null, numericos = NUMERICOS } = {}) {
  if (!estado || typeof estado !== 'object' || Array.isArray(estado))
    throw new Error('estado deve ser objeto');
  if (anterior !== null && !HEX64.test(anterior))
    throw new Error('anterior deve ser hash SHA-256 hex');
  const env = { schema: SCHEMA, versao: VERSAO, estado, ...(anterior ? { anterior } : {}) };
  return { ...env, hash: hashDe(env, new Set(numericos)) };
}

// Lança em qualquer desvio; devolve o próprio envelope se íntegro.
export function validarEnvelope(env, { numericos = NUMERICOS } = {}) {
  if (!env || typeof env !== 'object' || Array.isArray(env))
    throw new Error('envelope deve ser objeto');
  for (const k of Object.keys(env))
    if (!['schema', 'versao', 'hash', 'estado', 'anterior'].includes(k))
      throw new Error(`campo desconhecido no envelope: ${k}`);
  if (env.schema !== SCHEMA) throw new Error(`schema inválido: ${env.schema}`);
  if (env.versao !== VERSAO) throw new Error(`versao inválida: ${env.versao}`);
  if (typeof env.hash !== 'string' || !HEX64.test(env.hash))
    throw new Error('hash inválido');
  if (env.anterior !== undefined && !HEX64.test(env.anterior))
    throw new Error('anterior deve ser hash SHA-256 hex');
  if (!env.estado || typeof env.estado !== 'object' || Array.isArray(env.estado))
    throw new Error('estado deve ser objeto');
  const esperado = Buffer.from(hashDe(env, new Set(numericos)));
  if (!timingSafeEqual(esperado, Buffer.from(env.hash)))
    throw new Error('hash não confere (tamper/corrupção)');
  return env;
}

const parse = bruto => (typeof bruto === 'string' ? JSON.parse(bruto) : bruto);
async function lerValido(storage, chave, opts) {
  const bruto = await storage.get(chave);
  if (bruto === null || bruto === undefined) return null;
  return { bruto, envelope: validarEnvelope(parse(bruto), opts) };
}

// Grava nova revisão: antes, a revisão atual íntegra vira backup. Se a atual
// já está corrompida, o backup antigo é preservado (nunca sobrescrito por
// lixo) e a cadeia `anterior` aponta para ele.
export async function gravarEnvelope(storage, chave, estado, opts = {}) {
  let anterior = null;
  try {
    const atual = await lerValido(storage, chave, opts);
    if (atual) {
      await storage.put(`${chave}:anterior`, atual.bruto);
      anterior = atual.envelope.hash;
    }
  } catch {
    const backup = await lerValido(storage, `${chave}:anterior`, opts).catch(() => null);
    anterior = backup?.envelope.hash ?? null;
  }
  const envelope = criarEnvelope(estado, { ...opts, anterior });
  await storage.put(chave, envelope);
  return envelope;
}

// Lê a revisão atual; corrompida/ausente com backup íntegro -> recupera o
// anterior sinalizando. Sem nada gravado -> null. Corrompido sem backup
// íntegro -> lança (nunca devolve estado não verificado).
export async function lerEnvelope(storage, chave, opts = {}) {
  try {
    const atual = await lerValido(storage, chave, opts);
    if (atual) return { envelope: atual.envelope, recuperado: false };
  } catch (erro) {
    const backup = await lerValido(storage, `${chave}:anterior`, opts).catch(() => null);
    if (backup) return { envelope: backup.envelope, recuperado: true };
    throw erro;
  }
  const backup = await lerValido(storage, `${chave}:anterior`, opts).catch(() => null);
  return backup ? { envelope: backup.envelope, recuperado: true } : null;
}
