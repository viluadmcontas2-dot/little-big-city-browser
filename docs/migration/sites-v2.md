# Sites v2 • referência para migração

[Cliente original](https://little-big-city-browser.workspace-de-7046.chatgpt.site/?city=1) · Sites v2 · fonte `fcf25e4ebb594dd2e6f37c422dfe54b8441729a4` · `worker/index.js`

O parâmetro city=1 ativa o cliente antigo. O Sites injeta a identidade autenticada e vincula BUCKET ao armazenamento. O snapshot binário é da VM inteira. Preserve-o separado. Não use como saldo nem como segunda autoridade do Zero Big City. CidadeDO é a autoridade do Zero.

Em um Worker público, nunca confie em oai-authenticated-user-id fornecido pelo navegador. Verifique a sessão no servidor e derive ali o identificador da cidade. Mantenha segredos fora do cliente. Teste que contas distintas não enxergam a cidade uma da outra.

## Publicação e reversão do original

GitHub Pages serve o cliente via .github/workflows/pages.yml. O Worker é publicado separadamente no Sites. Para reverter o cliente, reverta a alteração no ramo publicado e confira version.json. Para reverter o Worker, publique novamente a versão salva compatível no Sites e confira o status da implantação. Reverter código não restaura dados. Não publique este exemplo como endpoint do Zero.

## Fonte original

```js
const limit = 12 * 1024 * 1024
const privateHeaders = {'cache-control':'private, no-store','content-type':'application/octet-stream','x-content-type-options':'nosniff'}
async function city(request, env) {
  const fail = status => new Response(null,{status,headers:privateHeaders})
  const user = request.headers.get('oai-authenticated-user-id')
  if (!user) return fail(401)
  if(!env.BUCKET) return fail(503)
  const key = 'city/v1/' + encodeURIComponent(user)
  const {method,headers} = request
  if(method==='GET'||method==='HEAD'){
    const record=method==='HEAD'?await env.BUCKET.head(key):await env.BUCKET.get(key)
    if(!record) return fail(204)
    return new Response(method==='HEAD'?null:record.body,{headers:{...privateHeaders,
      etag:record.httpEtag,'last-modified':record.uploaded.toUTCString()}})
  }
  if(method!=='PUT')return fail(405)
  if(headers.get('origin')!==new URL(request.url).origin || headers.get('content-type')!=='application/octet-stream')return fail(403)
  const match=headers.get('if-match'), first=headers.get('if-none-match')==='*'
  if(first?!!match:!/^"[a-f0-9]{32}"$/.test(match||''))return fail(428)
  const n=Number(headers.get('content-length'))
  if(!Number.isInteger(n)||n<1024||n>limit)return fail(413)
  const bytes=await request.arrayBuffer()
  if(bytes.byteLength!==n)return fail(400)
  const onlyIf=new Headers(first?{'if-none-match':'*'}:{'if-match':match})
  const written=await env.BUCKET.put(key,bytes,{onlyIf})
  if(!written)return fail(412)
  return new Response(null,{status:200,headers:{...privateHeaders,etag:written.httpEtag}})
}
const origin = 'https://viluadmcontas2-dot.github.io/little-big-city-browser/'
export default {
  async fetch(request, env) {
    const {pathname} = new URL(request.url)
    if(pathname==='/api/city') return city(request,env)
    if (!['GET','HEAD'].includes(request.method)) return new Response(null,{status:405})
    if (!/^\/[a-zA-Z0-9._/-]*$/.test(pathname)) return new Response(null,{status:404})
    // Only the public release is fetched. Never forward visitor headers or cookies.
    const url = origin + pathname.slice(1)
    try {
      const result = await fetch(url, {method:request.method,redirect:'error'})
      const headers = new Headers()
      headers.set('Content-Type', pathname.endsWith('.wasm') ? 'application/wasm' : result.headers.get('content-type') || 'application/octet-stream')
      headers.set('Cache-Control','no-cache')
      return new Response(result.body,{status:result.status,headers})
    } catch {
      return new Response('Publicação indisponível. Tente novamente em instantes.',{status:503})
    }
  }
}
```
