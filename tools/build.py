"""Build a static distribution. Keep the original JAR byte-for-byte unless overridden."""
import hashlib, json, os, shutil, zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
def digest(data):
    return hashlib.sha256(data).hexdigest()
jar=Path('original/game.jar')
expected='1779c32fa4d8cf70b42966c5541330f056a7bbc778b5643e8b8dcf8fb282fb19'
if digest(jar.read_bytes())!=expected:
    raise ValueError('Original game.jar failed integrity check')
out=Path('dist')
if out.exists():
    shutil.rmtree(out)
shutil.copytree('web',out)
shutil.copytree('vendor/runtime',out/'runtime')
target=out/'game.jar'
changes={p.relative_to('overrides').as_posix():p for p in Path('overrides').rglob('*') if p.is_file() and p.name!='.gitkeep'}
with zipfile.ZipFile(jar) as z:
    if z.testzip() or changes.keys()-set(z.namelist()):
        raise ValueError('Invalid archive or unknown override')
    if changes:
        with zipfile.ZipFile(target,'w') as dst:
            for item in z.infolist():
                name=item.filename
                dst.writestr(item, changes[name].read_bytes() if name in changes else z.read(name))
    else:
        shutil.copyfile(jar,target)
with zipfile.ZipFile(target) as z:
    assert not z.testzip() and b'GloftCITY' in z.read('META-INF/MANIFEST.MF')
    inventory=[dict(path=n,size=len(z.read(n)),sha256=digest(z.read(n)),modified=n in changes) for n in z.namelist()]
for p in ['index.html','main.js','runtime/dist/index.js','runtime/dist/static/wasm/547bbdb238.module.wasm']:
    assert (out/p).stat().st_size
meta=dict(commit=os.getenv('GITHUB_SHA','local'),original=expected,game=digest(target.read_bytes()),entries=inventory)
print(meta['commit'],meta['game'],len(inventory),'entries')

# One download for the isolated lab. Offsets refer to the original j.N()V constants.
with zipfile.ZipFile(target) as z, (out/'lab.bin').open('wb') as stream:
    z.extract('icon.png',out)
    for entry in inventory:
        entry['offset']=stream.tell()
        stream.write(z.read(entry['path']))
runtime=out/'runtime/dist/index.js'
source=runtime.read_text('utf8')
signature='getRenderScaleForWindow(){return 1}'
assert source.count(signature)==1
sample='return textureSample(sourceTexture, sourceSampler, uv);'
assert source.count(sample)==2 and 'nt=`' in source[:source.index(sample)]
shader=Path('tools/edges.wgsl').read_text('utf8')
source=source.replace(sample, '${window.cityEdges ? '+json.dumps(shader)+' : '+json.dumps(sample)+'}',1)
runtime.write_text(source.replace(signature,'getRenderScaleForWindow(){return window.cityScale===2?2:1}'),encoding='utf8')
(out/'version.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
