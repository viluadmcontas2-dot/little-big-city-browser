// ZERO BIG CITY worker isolado descartável: rota -> DO por cidade.
import { CidadeDO } from './endpoint.mjs';
export { CidadeDO };
export default {
  fetch(req, env) {
    const m = new URL(req.url).pathname.match(/^\/cidade\/([\w-]+)/);
    if (!m) return new Response(JSON.stringify({ok:false,erro:'rota_inexistente'}),{status:404,headers:{'content-type':'application/json'}});
    return env.CIDADE.get(env.CIDADE.idFromName(m[1])).fetch(req);
  }
};
