// ZERO BIG CITY cliente Ponytail: envia intenção, nunca saldo/delta.
// Outbox persistida (offline não perde ação), polling só com aba visível.
export function criarCliente({ base, cidade, token = null, storage, fetchFn = fetch,
                               visivel = () => globalThis.document?.visibilityState !== 'hidden',
                               intervaloMs = 5000 }) {
  const chaveOutbox = `zero-outbox:${cidade}`;
  let estado = null; // só o que o servidor devolve
  let outbox = JSON.parse(storage.getItem(chaveOutbox) ?? '[]');
  const salvarOutbox = () => storage.setItem(chaveOutbox, JSON.stringify(outbox));
  const headers = { 'content-type': 'application/json', ...(token ? { 'x-zero-token': token } : {}) };
  async function sincronizar() {
    const r = await fetchFn(`${base}/cidade/${cidade}?desde=${estado?.versao ?? 0}`, { headers });
    if (!r.ok) throw new Error(`sync ${r.status}`);
    const { cidade: c } = await r.json();
    estado = { versao: c.versao, saldo: c.saldo, snapshot: c.snapshot,
               eventos: [...(estado?.eventos ?? []), ...c.eventos] };
    return estado;
  }
  async function flush() {
    if (!estado) await sincronizar();
    while (outbox.length) {
      const item = outbox[0];
      let r;
      try {
        r = await fetchFn(`${base}/cidade/${cidade}/acao`, { method: 'POST', headers,
          body: JSON.stringify({ key: item.key, baseVersao: estado.versao, tipo: item.tipo }) });
      } catch { return estado; } // offline: fica na outbox
      if (r.status === 412) { await sincronizar(); continue; } // stale: relê e repete mesma key
      if (!r.ok) throw new Error(`acao ${r.status}`);
      const corpo = await r.json();
      estado = { ...estado, versao: corpo.versao, saldo: corpo.saldo };
      outbox.shift(); salvarOutbox();
    }
    return sincronizar();
  }
  return {
    get estado() { return estado; },
    get pendentes() { return outbox.length; },
    sincronizar, flush,
    async intencao(tipo) {
      outbox.push({ key: crypto.randomUUID(), tipo }); salvarOutbox();
      return flush();
    },
    iniciarPolling() {
      const t = setInterval(() => { if (visivel()) flush().catch(() => {}); }, intervaloMs);
      return () => clearInterval(t);
    },
  };
}
