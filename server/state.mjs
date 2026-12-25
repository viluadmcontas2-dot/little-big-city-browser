// ZERO BIG CITY fundação Ponytail: um estado canônico, ações idempotentes,
// CAS anti-stale e event log recuperável. Sem dependência; storage é injetado
// (Map em teste, Durable Object/KV/D1 no deploy) com get/put síncronos ou async.
// shortcut: serialização por cidade fica no storage (DO = 1 objeto/cidade);
// trocar por lock transacional se o backend não serializar escritas.
export function criarCidade({ id, saldo = 0, snapshot = null } = {}) {
  if (!id) throw new Error('id obrigatório');
  return { id, versao: 0, saldo, snapshot, eventos: [], aplicadas: {} };
}

export async function aplicarAcao(storage, cidadeId, { key, baseVersao, delta, tipo = 'economia' }) {
  if (!key || !Number.isInteger(delta)) throw new Error('key e delta inteiro obrigatórios');
  const cidade = await storage.get(cidadeId);
  if (!cidade) return { ok: false, erro: 'cidade_inexistente' };
  if (cidade.aplicadas[key]) return { ok: true, duplicada: true, ...cidade.aplicadas[key] };
  if (baseVersao !== cidade.versao)
    return { ok: false, erro: 'stale', versaoAtual: cidade.versao, saldo: cidade.saldo };
  if (cidade.saldo + delta < 0) return { ok: false, erro: 'saldo_insuficiente', saldo: cidade.saldo };
  cidade.saldo += delta;
  cidade.versao += 1;
  const evento = { seq: cidade.versao, key, tipo, delta, saldo: cidade.saldo, at: Date.now() };
  cidade.eventos.push(evento);
  cidade.aplicadas[key] = { versao: cidade.versao, saldo: cidade.saldo };
  await storage.put(cidadeId, cidade);
  return { ok: true, duplicada: false, versao: cidade.versao, saldo: cidade.saldo, evento };
}

export async function lerCidade(storage, cidadeId, desdeSeq = 0) {
  const c = await storage.get(cidadeId);
  if (!c) return null;
  return { id: c.id, versao: c.versao, saldo: c.saldo, snapshot: c.snapshot,
           eventos: c.eventos.filter(e => e.seq > desdeSeq) };
}

// Importa save existente sem destruí-lo: snapshot vira base, saldo preservado.
export async function importarSave(storage, cidadeId, snapshot, saldo) {
  if (await storage.get(cidadeId)) return { ok: false, erro: 'ja_existe' };
  const cidade = criarCidade({ id: cidadeId, saldo, snapshot });
  await storage.put(cidadeId, cidade);
  return { ok: true, versao: 0, saldo };
}

// Intenção do cliente: servidor decide o delta (whitelist RE). Cliente nunca
// manda saldo nem delta. Casa popular: +50 moedas/coleta (provado no feed).
export const INTENCOES = { 'coletar-casa-popular': 50 };
export async function aplicarIntencao(storage, cidadeId, { key, baseVersao, tipo }) {
  const delta = INTENCOES[tipo];
  if (!Number.isInteger(delta)) return { ok: false, erro: 'intencao_desconhecida' };
  return aplicarAcao(storage, cidadeId, { key, baseVersao, delta, tipo });
}
