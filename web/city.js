const endpoint='/api/city'
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms))
const message=document.querySelector('output')
const save=document.querySelector('#save')
const notice=document.querySelector('#notice')

export async function connect(){
  const response=await fetch(endpoint,{cache:'no-store'})
  if(response.status===401){
    message.innerHTML='<strong>Minha cidade</strong><p>Entre com a mesma conta no computador e no celular. Esse espaço começa separado das partidas locais.</p><a target="_top" href="/signin-with-chatgpt?return_to=%2F%3Fcity%3D1">Entrar com ChatGPT</a> · <a href="./">Jogar localmente</a>'
    message.querySelector("a").href="/signin-with-chatgpt?return_to="+encodeURIComponent("/?city=1"+(window.cityEdges?"&scale=edges":window.cityScale===2?"&scale=2":""))
    return null
  }
  if(![200,204].includes(response.status)||response.headers.get('content-type')!=='application/octet-stream')throw Error('Servidor da cidade indisponível. Tente novamente.')
  let etag=response.headers.get('etag')
  const state=response.status===200?new Uint8Array(await response.arrayBuffer()):null
  if(state && (!etag || state.length<1024))throw Error('Não foi possível validar o progresso. Nenhum dado foi substituído.')
  return async game=>{
    const frames=()=>game.getPerformanceSnapshot()?.experience.presentedFrames||0
    if(state){
      message.textContent='Abrindo sua cidade…'
      const previous=frames()
      game.loadState(state)
      const end=performance.now()+18000
      while(frames()<previous+4 && performance.now()<end)await delay(150)
      if(frames()<previous+4)throw Error('Não foi possível retomar a cidade. Atualize a página. O arquivo salvo foi preservado.')
    }
    let busy=false,conflict=false,changed=0,saved=0,last=0
    const canvas=document.querySelector('canvas')
    canvas.addEventListener('pointerup',()=>{changed++;last=Date.now()})
    document.addEventListener('keyup',()=>{changed++;last=Date.now()})
    async function checkpoint(){
      if(busy||conflict)return
      busy=true
      save.disabled=true
      notice.textContent='Salvando…'
      const revision=changed
      try{
        // Avoid restoring a suspended event queue halfway through a repaint.
        const deadline=performance.now()+3500
        while(game.dumpThreads().includes('RepaintEventProducer')){
          if(performance.now()>deadline)throw Error('Aguarde o fim da animação e tente salvar novamente.')
          await delay(5)
        }
        const data=await game.saveState()
        if(!data || data.length<1024 || data.length>12*1024*1024)throw Error('Não foi possível capturar a cidade.')
        const precondition=etag?{'If-Match':etag}:{'If-None-Match':'*'}
        const r=await fetch(endpoint,{method:'PUT',headers:{'Content-Type':'application/octet-stream',...precondition},body:data,signal:AbortSignal.timeout(30000)})
        if(r.status===412){
          conflict=true
          notice.innerHTML='Outra sessão salvou antes. <a href="?city=1">Abrir versão do servidor</a>'
          return
        }
        if(!r.ok || !r.headers.get('etag'))throw Error('Não salvou. Confira a conexão e tente novamente.')
        etag=r.headers.get('etag')
        saved=revision
        notice.textContent='Salvo às '+new Date().toLocaleTimeString('pt-BR')
      }catch(error){notice.textContent=error.message||'Erro ao salvar.'}
      finally{busy=false;save.disabled=conflict}
    }
    save.addEventListener('click',checkpoint)
    document.querySelector('#cloud').hidden=false
    notice.textContent=state?'Cidade recuperada':'Salve antes de trocar de aparelho'
    setInterval(()=>{
      if(!document.hidden && changed!==saved && Date.now()-last>2000)checkpoint()
    },90000)
    window.addEventListener('beforeunload',event=>{
      if(busy||changed!==saved){event.preventDefault();event.returnValue=true}
    })
  }
}
