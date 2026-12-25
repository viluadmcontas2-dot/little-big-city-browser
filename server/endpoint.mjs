// ZERO BIG CITY endpoint isolado Ponytail: liga state+envelope num handler
// fetch (Worker/DO) e num adapter HTTP node p/ teste local. Save descartável.
// AUTH B/G (menor completa gratuita, sem serviço pago):
// - Conta criada no servidor (POST /conta): id aleatório + código de acesso
//   aleatório exibido UMA vez; no DO guarda só sha256(código) -> conta.
//   Entrar em outro aparelho: POST /entrar {codigo} (ou link ?codigo=...).
// - Sessão: cookie HttpOnly/SameSite=Lax assinado HMAC-SHA256 com ZERO_TOKEN
//   como chave (secret nunca sai do servidor; browser nunca vê token).
// - Cidade vinculada ao dono (chave `dono:<id>` no DO da cidade): sem sessão
//   401, outra conta 403, cookie adulterado/expirado 401.
// - Cidade legada sem dono (ZBC-OWN1): sem prova de titularidade ninguém
//   lê, escreve ou vincula (403 sem_dono), nem em corrida; dono/snapshot
//   intactos. Recuperação de legada é etapa futura, fora daqui.
// - Rota direta /cidade/* (sem x-zero-via=api) continua só p/ quem tem o
//   token interno (agentes/servidor); o worker injeta token+via só em /api.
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

const json = (status, corpo, extra = {}) =>
  new Response(JSON.stringify(corpo), { status, headers: { 'content-type': 'application/json', ...extra } });

// --- sessão HMAC (WebCrypto: Node >=19 e Workers) ---
const enc = new TextEncoder();
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
const aleatorio = () => hex(crypto.getRandomValues(new Uint8Array(16)).buffer); // 128 bits
async function hmac(chave, texto) {
  const k = await crypto.subtle.importKey('raw', enc.encode(chave), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', k, enc.encode(texto)));
}
const sha256 = async texto => hex(await crypto.subtle.digest('SHA-256', enc.encode(texto)));
const igual = (a, b) => { // comparação em tempo constante p/ hex do mesmo tamanho
  if (typeof a !== 'string' || typeof b !== 'string' || a.length !== b.length) return false;
  let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
};
const SESSAO_DIAS = 365;
export async function criarSessao(chave, conta) {
  const exp = Math.floor(Date.now() / 1000) + SESSAO_DIAS * 86400;
  return `${conta}.${exp}.${await hmac(chave, `${conta}.${exp}`)}`;
}
export async function lerSessao(chave, req) {
  const bruto = (req.headers.get('cookie') ?? '').match(/(?:^|;\s*)zero_sessao=([\w.-]+)/)?.[1];
  const [conta, exp, assinatura] = (bruto ?? '').split('.');
  if (!/^[0-9a-f]{32}$/.test(conta ?? '') || !/^\d+$/.test(exp ?? '') || Number(exp) < Date.now() / 1000) return null;
  return igual(assinatura, await hmac(chave, `${conta}.${exp}`)) ? conta : null;
}
const cookieSessao = valor =>
  `zero_sessao=${valor}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=${SESSAO_DIAS * 86400}`;

export function criarHandler(raw, { token = null } = {}) {
  const storage = envelopeStorage(raw);
  const chave = token ?? 'zero-dev-sem-secret'; // dev local sem secret; prod usa ZERO_TOKEN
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
    const viaApi = req.headers.get('x-zero-via') === 'api'; // só o worker marca (sobrescreve)
    try {
      // --- conta/sessão (DO registro 'contas': guarda só hash do código) ---
      if (url.pathname === '/conta' || url.pathname === '/entrar' || url.pathname === '/sessao' || url.pathname === '/sair') {
        if (!viaApi) return json(404, { ok: false, erro: 'rota_inexistente' });
        if (url.pathname === '/sessao') {
          const conta = await lerSessao(chave, req);
          return conta ? json(200, { ok: true, conta }) : json(401, { ok: false, erro: 'sem_sessao' });
        }
        if (url.pathname === '/sair')
          return json(200, { ok: true }, { 'set-cookie': 'zero_sessao=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0' });
        if (req.method !== 'POST') return json(405, { ok: false, erro: 'metodo' });
        if (url.pathname === '/conta') {
          const conta = aleatorio(), codigo = aleatorio();
          await raw.put(`codigo:${await sha256(codigo)}`, conta); // código puro nunca persiste
          return json(201, { ok: true, conta, codigo },
            { 'set-cookie': cookieSessao(await criarSessao(chave, conta)) });
        }
        const corpo = await req.json().catch(() => null);
        const codigo = typeof corpo?.codigo === 'string' ? corpo.codigo.trim().toLowerCase() : '';
        const conta = /^[0-9a-f]{32}$/.test(codigo) ? await raw.get(`codigo:${await sha256(codigo)}`) : null;
        if (!conta) return json(401, { ok: false, erro: 'codigo_invalido' });
        return json(200, { ok: true, conta }, { 'set-cookie': cookieSessao(await criarSessao(chave, conta)) });
      }
      const m = url.pathname.match(/^\/cidade\/([\w-]+)(\/acao|\/importar|\/reivindicar)?$/);
      if (!m) return json(404, { ok: false, erro: 'rota_inexistente' });
      const [, id, sub] = m;
      // Via /api: sessão obrigatória e cidade só do dono. Direto+token: agente.
      let conta = null;
      if (viaApi) {
        conta = await lerSessao(chave, req);
        if (!conta) return json(401, { ok: false, erro: 'sem_sessao' });
      }
      const dono = await raw.get(`dono:${id}`);
      if (viaApi && dono && dono !== conta) return json(403, { ok: false, erro: 'outra_conta' });
      if (!sub && req.method === 'GET') {
        const cidade = await lerCidade(storage, id, Number(url.searchParams.get('desde') ?? 0));
        if (!cidade) return json(404, { ok: false, erro: 'cidade_inexistente' });
        if (viaApi && !dono) return json(403, { ok: false, erro: 'sem_dono' }); // legada: reivindicar antes
        return json(200, { ok: true, cidade });
      }
      if (req.method !== 'POST') return json(405, { ok: false, erro: 'metodo' });
      const corpo = await req.json().catch(() => null);
      if (!corpo || typeof corpo !== 'object') return json(400, { ok: false, erro: 'json_invalido' });
      return await serial(id, async () => {
        const donoAgora = await raw.get(`dono:${id}`); // relê dentro da fila (corrida de reivindicação)
        if (viaApi && donoAgora && donoAgora !== conta) return json(403, { ok: false, erro: 'outra_conta' });
        if (sub === '/reivindicar') {
          if (!viaApi) return json(404, { ok: false, erro: 'rota_inexistente' });
          if (!(await lerCidade(storage, id))) return json(404, { ok: false, erro: 'cidade_inexistente' });
          if (!donoAgora) return json(403, { ok: false, erro: 'sem_dono' }); // sem prova, sem vínculo
          return json(200, { ok: true, dono: conta });
        }
        if (sub === '/importar') {
          // Legada existente sem dono: importar não vincula nem sobrescreve.
          if (viaApi && !donoAgora && await lerCidade(storage, id)) return json(403, { ok: false, erro: 'sem_dono' });
          if (!Number.isInteger(corpo.saldo) || corpo.saldo < 0 || corpo.saldo > 10000000) return json(400, { ok: false, erro: 'saldo_invalido' });
          if (corpo.snapshot != null && JSON.stringify(corpo.snapshot).length > 16*1024*1024) return json(400, { ok: false, erro: 'snapshot_invalido' });
          const r = await importarSave(storage, id, corpo.snapshot ?? null, corpo.saldo);
          if (r.ok && viaApi && !donoAgora) await raw.put(`dono:${id}`, conta); // nasce vinculada
          return json(r.ok ? 201 : 409, r);
        }
        if (sub === '/acao') {
          if (viaApi && !donoAgora) return json(403, { ok: false, erro: 'sem_dono' });
          // Cliente envia intenção, nunca saldo/delta: servidor decide.
          if ('saldo' in corpo || 'delta' in corpo) return json(422, { ok: false, erro: 'intencao_invalida' });
          if (typeof corpo.key !== 'string' || !corpo.key || !Number.isInteger(corpo.baseVersao)) return json(400, { ok: false, erro: 'key_ou_base_invalida' });
          const r = await aplicarIntencao(storage, id, corpo);
          return json(r.ok ? 200 : r.erro === 'stale' ? 412 : r.erro === 'key_reutilizada' ? 409 : r.erro === 'cidade_inexistente' ? 404 : 422, r);
        }
        return json(404, { ok: false, erro: 'rota_inexistente' });
      });
    } catch (e) { return json(500, { ok: false, erro: String(e.message ?? e) }); }
  };
}

// Durable Object: 1 objeto/cidade (+1 registro 'contas'), storage do DO como raw.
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
    // set-cookie pode repetir: getSetCookie preserva; Object.fromEntries juntaria.
    const headers = Object.fromEntries(r.headers);
    const cookies = r.headers.getSetCookie?.() ?? [];
    if (cookies.length) headers['set-cookie'] = cookies;
    res.writeHead(r.status, headers);
    res.end(await r.text());
  });
  await new Promise(ok => server.listen(porta, '127.0.0.1', ok));
  return { server, url: `http://127.0.0.1:${server.address().port}` };
}
