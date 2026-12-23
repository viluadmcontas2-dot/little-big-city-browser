"""Build the web atlas and exact numeric table exports from the deployed JAR."""
import gzip,json,struct,zipfile,sys
from pathlib import Path
from packs import segments, catalog, blocks, decode, join
from sprites import parse
from missions.extrair import extrair

def table(data):
    cols,rows=struct.unpack_from('<HH',data,4)
    fmt='<'+''.join({1:'b',2:'h',4:'i'}[k] for k in data[8:8+cols])
    assert data[8+cols]==72 and len(data)==9+cols+rows*struct.calcsize(fmt)
    return list(struct.iter_unpack(fmt,data[9+cols:]))
def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def build(dest):
    target=dest/'atlas'
    target.mkdir(exist_ok=True)
    jar=dest/'game.jar'
    with zipfile.ZipFile(jar) as z:
        names=list(catalog(z))
        for i,r in enumerate(names):r['source_id'],r['id']=r['id'],i
        records={(r['pack'],r['index']):r for r in names}
        assert len(names)==len(records)==296
        count=0
        for i in range(1,11):
            pack=f's{i:02}'
            for path,low,prefix,parts in segments(z,pack):
                assert join(prefix,parts)==z.read(path)
                for j,b in enumerate(parts):
                    r=records[pack,j+low]
                    d=decode(b)
                    m=parse(d)
                    assert m['codec']==22018 and m['palettes']==1 and m['pf'] in (17476,34952)
                    images=[]
                    for k,((w,h),(offset,size)) in enumerate(zip(m['modules'],m['spans'])):
                        if size:
                            assert size==w*h and max(d[offset:offset+size])<m['colors']
                            images.append([k,w,h,offset])
                    count+=len(images)
                    r.update(file=path,part=j,header=len(prefix),entries=len(parts),images=images,
                             colors=m['colors'],palette=m['pal_offset'],bits=16 if m['pf']==17476 else 32,
                             frames=m['frames'],animations=m['animations'])
                    (target/f"{r['id']}.bin").write_bytes(gzip.compress(d,mtime=0))
        assert len(set(r['id'] for r in names))==len(names)
        tables={i:table(d) for i,d in enumerate(blocks(z,'9')) if i!=12}
        dump(target/'tables.json',tables)
        dump(target/'missions.json',extrair(jar))
        dump(target/'index.json',names)
        print('Sprites:',len(names),'indexed images:',count,'buildings/objects:',len(tables[0]))
if __name__=='__main__': build(Path(sys.argv[1] if len(sys.argv)>1 else 'dist'))
