const $=id=>document.getElementById(id)
const bank=$('bank'),part=$('part')
let records,current,raw,request=0
function draw(){
  const [id,w,h,pos]=current.images[Number(part.value)]
  const palette=new Uint32Array(current.colors)
  const view=new DataView(raw.buffer)
  $('palette').replaceChildren()
  for(let i=0;i<palette.length;i++){
    const p=current.palette+i*current.bits/8
    let c
    if(current.bits===16){
      const v=view.getUint16(p,true)
      c=((v>>12)*17<<24)|((v>>8&15)*17<<16)|((v>>4&15)*17<<8)|(v&15)*17
    }else c=view.getUint32(p,true)
    const r=c>>>16&255,g=c>>>8&255,b=c&255,a=c>>>24
    palette[i]=r|g<<8|b<<16|a<<24
    const swatch=document.createElement('i')
    swatch.style.backgroundColor='rgba('+[r,g,b,a/255].join(',')+')'
    swatch.title=i+' · '+swatch.style.backgroundColor
    $('palette').append(swatch)
  }
  const pixels=Uint32Array.from(raw.subarray(pos,pos+w*h),v=>palette[v])
  const doubled=new Uint32Array(w*h*4)
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const i=y*w+x,at=4*w*y+2*x
    const c=pixels[i],l=x?pixels[i-1]:c,r=x<w-1?pixels[i+1]:c
    const t=y?pixels[i-w]:c,b=y<h-1?pixels[i+w]:c
    const edge=t!==b&&l!==r
    doubled[at]=edge&&l===t?l:c
    doubled[at+1]=edge&&t===r?r:c
    doubled[at+2*w]=edge&&l===b?l:c
    doubled[at+2*w+1]=edge&&b===r?r:c
  }
  for(const [canvas,link,buf,f] of [[$('source'),$('original'),pixels,1],[$('scaled'),$('enhanced'),doubled,2]]){
    canvas.width=w*f; canvas.height=h*f
    canvas.style.width='88%'
    canvas.style.height='88%'
    canvas.style.maxHeight='90%'
    canvas.style.objectFit='contain'
    canvas.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(buf.buffer),w*f,h*f),0,0)
    link.href=canvas.toDataURL()
    link.download=current.name+'-'+id+'-'+f+'x.png'
  }
  $('info').textContent=[current.file,'módulo '+id,w+' × '+h+' px',palette.length+' cores',current.frames+' quadros',current.animations+' animações'].join(' · ')
}
async function load(){
  const ticket=++request
  const r=records[bank.value]
  part.disabled=true
  $('info').textContent='Carregando…'
  const response=await fetch('atlas/'+r.id+'.bin')
  if(!response.ok)throw Error()
  const bytes=await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  if(ticket!==request)return
  current=r;raw=new Uint8Array(bytes)
  part.replaceChildren(...r.images.map(([id,w,h],i)=>new Option('Módulo '+id+'  ·  '+w+' × '+h,i)))
  part.disabled=false
  draw()
}
function error(){ $('info').textContent='Não foi possível abrir o recurso. Atualize a página.' }
async function init(){
  records=await (await fetch('atlas/index.json')).json()
  const total=records.reduce((n,r)=>n+r.images.length,0)
  $('summary').textContent=records.length+' conjuntos e '+total.toLocaleString('pt-BR')+' imagens. Compare os contornos na mesma escala de exibição.'
  for(const r of [...records].sort((a,b)=>a.name.localeCompare(b.name)))bank.add(new Option(r.name,r.id))
  bank.value='268'
  bank.onchange=()=>load().catch(error)
  part.onchange=draw
  await load()
}
init().catch(error)
