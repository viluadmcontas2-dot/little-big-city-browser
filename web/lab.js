export async function loadLab(params) {
  const [index,binary] = await Promise.all(['version.json','lab.bin'].map(path=>fetch(path,{cache:'no-store'})))
  if (!index.ok || !binary.ok) throw Error('O laboratório ainda não carregou. Atualize a página.')
  const {entries} = await index.json()
  const data = await binary.arrayBuffer()
  const jar = entries.map(({path:name,offset,size})=>({name,data:new Uint8Array(data,offset,size)}))
  const code = jar.find(item=>item.name==='j.class').data
  const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',code)),b=>b.toString(16).padStart(2,'0')).join('')
  if (hash!=='8e428fcacb240b9076d8f586ac95b56d3ffc583ffd4147e9855d486558ce0e00') throw Error('Versão da economia incompatível. Abra o jogo original.')
  // sipush, bipush, sipush in j.N()V. Retain opcode widths and StackMap offsets.
  const view = new DataView(code.buffer,code.byteOffset,code.length)
  const values = {}
  for (const [key,base,max,offset] of [['coins',2000,32767,48592],['cash',10,127,48598],['goods',200,32767,48603]]) {
    const n = params.has(key) ? Number(params.get(key)) : base
    if (!Number.isInteger(n) || n<0 || n>max) throw Error('Saldo inicial fora do intervalo.')
    if (max===127) view.setInt8(offset,n)
    else view.setInt16(offset,n)
    values[key]=n
  }
  const midletId='city-lab-v1-'+Object.values(values).join('-')
  return {jar,midletId}
}
