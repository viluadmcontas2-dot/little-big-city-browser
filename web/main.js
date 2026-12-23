// Resume the emulator's audio contexts on a real user gesture.
if(window.AudioContext){
  const contexts = new Set()
  window.AudioContext = class extends AudioContext {
    constructor(...args){
      super(...args)
      contexts.add(this)
      this.addEventListener('statechange',()=>{if(this.state==='closed')contexts.delete(this)})
    }
  }
  for(const event of ['pointerdown','pointerup','keydown']) window.addEventListener(event,()=>{
    for(const ctx of contexts) if(ctx.state==='suspended') ctx.resume().catch(console.warn)
  },true)
}
const canvas = document.querySelector('canvas')
const status = document.querySelector('output')
async function start(){
  if (!navigator.gpu) throw Error('WebGPU indisponível. Abra no Chrome com aceleração gráfica em HTTPS ou localhost.')
  const params=new URLSearchParams(location.search)
  window.cityEdges=params.get('scale')==='edges'
  window.cityScale=window.cityEdges || params.get('scale')==='2'?2:1
  const {J2MEWeb} = await import('./runtime/dist/index.js')
  const cloud=params.get('city')==='1' && params.get('lab')!=='1'
  const resume=cloud?await (await import('./city.js')).connect():null
  if(cloud && !resume)return
  let options
  if(params.get('lab')==='1') {
    const {loadLab}=await import('./lab.js')
    options=await loadLab(params)
  } else {
    const response=await fetch('game.jar')
    if(!response.ok) throw Error('Falha ao abrir o JAR.')
    options={jar:await response.arrayBuffer(),midletId:cloud?'city-cloud-'+crypto.randomUUID():'GloftCITY'}
  }
  if(cloud)window.addEventListener("pagehide",e=>{if(!e.persisted)indexedDB.deleteDatabase("j2me-rms-"+options.midletId)},{once:true})
  const game = new J2MEWeb({canvas,...options,performanceMonitor:{enabled:true}})
  // The MIDlet draws landscape on a portrait device. Undo the display rotation for input.
  for(const name of ['touchstart','touchmove','touchend','mousedown','mouseup','mousemove','mouseleave']){
    canvas.addEventListener(name, event=>event.stopImmediatePropagation(),true)
  }
  let active=null
  function pointer(event){
    const down = event.type==='pointerdown'
    if (down && active===null) {
      active=event.pointerId
      canvas.setPointerCapture(active)
    }
    if(active!==event.pointerId) return
    event.preventDefault()
    const bounds=canvas.getBoundingClientRect()
    const x=Math.max(0,Math.min(479,479-Math.floor((event.clientY-bounds.top)*480/bounds.height)))
    const y=Math.max(0,Math.min(799,Math.floor((event.clientX-bounds.left)*800/bounds.width)))
    if(down) game.input.triggerPointerPressed(x,y)
    else if(event.type==='pointermove') game.input.triggerPointerDragged(x,y)
    else { active=null; game.input.triggerPointerReleased(x,y) }
  }
  await game.start()
  for(const name of ['pointerdown','pointermove','pointerup','pointercancel']) canvas.addEventListener(name,pointer)
  if(resume)await resume(game)
  status.hidden=true
  window.cityPerformance=()=>game.getPerformanceSnapshot()
}
start().catch(error=>{status.hidden=false;status.textContent=error.message;console.error(error)})
