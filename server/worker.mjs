// ZERO BIG CITY worker canônico único: cliente original portado (assets) +
// estado canônico (DO 1/cidade). Cliente envia intenção, nunca saldo.
// AUTH B/G: /api exige sessão (cookie HMAC) e cidade do dono — ver endpoint.
// O worker só marca a origem interna (x-zero-via + token servidor->DO, ambos
// sobrescritos aqui: browser não forja nem vê o secret). Sem sessão -> 401
// no DO. Rota direta /cidade/* não injeta nada: só agente com token entra.
import { CidadeDO } from './endpoint.mjs';
export { CidadeDO };
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const api = url.pathname.match(/^\/api(\/(?:conta|entrar|sessao|sair)|(\/cidade\/([\w-]+)(?:\/acao|\/importar|\/reivindicar)?))$/);
    const direto = url.pathname.match(/^\/cidade\/([\w-]+)/);
    if (api || direto) {
      const headers = new Headers(req.headers);
      let alvo, instancia;
      if (api) {
        headers.set('x-zero-via', 'api');
        if (env.ZERO_TOKEN) headers.set('x-zero-token', env.ZERO_TOKEN);
        alvo = api[1] + url.search;
        instancia = api[3] ?? 'contas'; // conta/sessão no DO registro; cidade no DO dela
      } else {
        headers.delete('x-zero-via'); // direto nunca vira "via api" por header do cliente
        alvo = url.pathname + url.search;
        instancia = direto[1];
      }
      const corpo = ['GET', 'HEAD'].includes(req.method) ? undefined : await req.arrayBuffer();
      return env.CIDADE.get(env.CIDADE.idFromName(instancia))
        .fetch(new Request(new URL(alvo, url.origin), { method: req.method, headers, body: corpo }));
    }
    if (url.pathname === '/') { url.pathname = '/index.html'; req = new Request(url, req); }
    const res = await env.ASSETS.fetch(req);
    // Immutable só onde a URL identifica o conteúdo: wasm com hash no nome e
    // jar versionado (?v=<hash>). HTML/JS sem hash revalidam sempre.
    const imutavel = /\/[0-9a-f]{8,}\.module\.wasm$/.test(url.pathname)
      || (url.pathname === '/game.jar' && /^[0-9a-f]{8,}$/.test(url.searchParams.get('v') ?? ''));
    if (!imutavel || !res.ok) return res;
    const headers = new Headers(res.headers);
    headers.set('cache-control', 'public, max-age=31536000, immutable');
    return new Response(res.body, { status: res.status, headers });
  }
};

--3f2c9f16ce9fa09f2a2b69cdc801ed630402ed07a109948f05131f58e177--
