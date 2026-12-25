// ZERO BIG CITY endpoint isolado Ponytail: liga state+envelope num handler
// fetch (Worker/DO) e num adapter HTTP node p/ teste local. Save descartável.
// shortcut: auth = token compartilhado opcional; conta/sessão real entra com B/G.
import { aplicarIntencao, importarSave, lerCidade } from './state.mjs';
import { gravarEnvelope, lerEnvelope } from './envelope.mjs';

// Storage de cidade sobre envelope: leitura valida hash e recupera backup;
// gravação mantém revisão anterior. Raw = get/put (Map, DO storage, KV).
export function envelopeStorage(raw) {
  return {
    async get(id) {
      const r = await lerEnvelope(raw, `cidade:${id}`);
      return r ? structuredClone(r.envelope.estado) : null;
    },
    // Clone: storage que guarda referência (Map) não pode ver mutação futura.
    async put(id, cidade) { await gravarEnvelope(raw, `cidade:${id}`, structuredClone(cidade)); },
  };
}

const json = (status, corpo) =>
  new Response(JSON.stringify(corpo), { status, headers: { 'content-type': 'application/json' } });

export function criarHandler(raw, { token = null } = {}) {
  const storage = envelopeStorage(raw);
  // Serializa por cidade neste processo/DO: sem corrida entre dois clientes.
  const filas = new Map();
  const serial = (id, fn) => {
    const p = (filas.get(id) ?? Promise.resolve()).then(fn, fn);
    filas.set(id, p.catch(() => {}));
    return p;
  };
  return async req => {
    if (token && req.headers.get('x-zero-token') !== token) return json(401, { ok: false, erro: 'unauthorized' });
    const url = new URL(req.url);
    const m = url.pathname.match(/^\/cidade\/([\w-]+)(\/acao|\/importar)?$/);
    if (!m) return json(404, { ok: false, erro: 'rota_inexistente' });
    const [, id, sub] = m;
    try {
      if (!sub && req.method === 'GET') {
        const cidade = await lerCidade(storage, id, Number(url.searchParams.get('desde') ?? 0));
        return cidade ? json(200, { ok: true, cidade }) : json(404, { ok: false, erro: 'cidade_inexistente' });
      }
      if (req.method !== 'POST') return json(405, { ok: false, erro: 'metodo' });
      const corpo = await req.json().catch(() => null);
      if (!corpo || typeof corpo !== 'object') return json(400, { ok: false, erro: 'json_invalido' });
      return await serial(id, async () => {
        if (sub === '/importar') {
          if (!Number.isInteger(corpo.saldo) || corpo.saldo < 0) return json(400, { ok: false, erro: 'saldo_invalido' });
          const r = await importarSave(storage, id, corpo.snapshot ?? null, corpo.saldo);
          return json(r.ok ? 201 : 409, r);
        }
        if (sub === '/acao') {
          // Cliente envia intenção, nunca saldo/delta: servidor decide.
          if ('saldo' in corpo || 'delta' in corpo) return json(422, { ok: false, erro: 'intencao_invalida' });
          const r = await aplicarIntencao(storage, id, corpo);
          return json(r.ok ? 200 : r.erro === 'stale' ? 412 : r.erro === 'cidade_inexistente' ? 404 : 422, r);
        }
        return json(404, { ok: false, erro: 'rota_inexistente' });
      });
    } catch (e) { return json(500, { ok: false, erro: String(e.message ?? e) }); }
  };
}

// Durable Object: 1 objeto/cidade, storage do DO como raw. Deploy isolado.
export class CidadeDO {
  constructor(state, env) {
    this.handler = criarHandler({
      get: k => state.storage.get(k).then(v => v ?? null),
      put: (k, v) => state.storage.put(k, v),
    }, { token: env?.ZERO_TOKEN ?? null });
  }
  fetch(req) { return this.handler(req); }
}

// Adapter HTTP node (teste local/dois clientes reais via fetch).
export async function servirHttp(handler, porta = 0) {
  const { createServer } = await import('node:http');
  const server = createServer(async (req, res) => {
    const chunks = []; for await (const c of req) chunks.push(c);
    const r = await handler(new Request(`http://localhost${req.url}`, {
      method: req.method, headers: req.headers,
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : Buffer.concat(chunks),
    }));
    res.writeHead(r.status, Object.fromEntries(r.headers));
    res.end(await r.text());
  });
  await new Promise(ok => server.listen(porta, '127.0.0.1', ok));
  return { server, url: `http://127.0.0.1:${server.address().port}` };
}
