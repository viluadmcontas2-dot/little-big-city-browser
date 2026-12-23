import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {loadLab} from '../web/lab.js'
globalThis.fetch=async name=>new Response(await readFile(new URL('../dist/'+name,import.meta.url)))
const run=s=>loadLab(new URLSearchParams(s))
const j=options=>options.jar.find(entry=>entry.name==='j.class').data
const initial=await run('')
const edited=await run('coins=3456&cash=27&goods=321')
const d=j(edited), v=new DataView(d.buffer,d.byteOffset,d.byteLength)
assert.deepEqual([v.getInt16(48592),v.getInt8(48598),v.getInt16(48603)],[3456,27,321])
assert.notEqual(initial.midletId,edited.midletId)
assert.notEqual(edited.midletId,'GloftCITY')
for(const query of ['cash=128','coins=-1','goods=2.5','coins=NaN']) await assert.rejects(run(query))
const meta=JSON.parse(await readFile('dist/version.json'))
for(const [idx,entry] of initial.jar.entries()){
  const hash=await crypto.subtle.digest('SHA-256',entry.data)
  assert.equal(Buffer.from(hash).toString('hex'),meta.entries[idx].sha256)
}
console.log('Lab validated',initial.jar.length,'original entries and bounded initial balances')
