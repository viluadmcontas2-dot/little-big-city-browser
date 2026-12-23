"""Little Big City 1.2.1 segmented resource files (j.bf, j.ap, j.ao)."""
import zipfile,struct,lzma,json
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
JAR=ROOT/'original/game.jar'
def segments(z,name):
    raw=z.read(name)
    count,n=struct.unpack_from('<HH',raw)
    starts=[*struct.unpack_from(f'<{n}H',raw,4),count]
    assert starts[0]==0 and starts==sorted(set(starts))
    for k,(low,high) in enumerate(zip(starts,starts[1:])):
        path=name if not k else f'{name}.{k}'
        data=z.read(path)
        p=4+2*n if not k else 0
        offsets=struct.unpack_from(f'<{high-low+1}I',data,p)
        assert offsets[0]==p+4*len(offsets) and offsets[-1]==len(data) and list(offsets)==sorted(offsets)
        yield path,low,data[:p],[data[a:b] for a,b in zip(offsets,offsets[1:])]
def decode(raw):
    if not raw:return b''
    if raw[0]<127:return raw[1:]
    return lzma.decompress(raw[1:],format=lzma.FORMAT_ALONE)
def blocks(z,name):
    return [decode(b) for path,low,prefix,parts in segments(z,name) for b in parts]
def join(prefix,parts):
    offsets=[len(prefix)+4*(len(parts)+1)]
    for b in parts:offsets.append(offsets[-1]+len(b))
    return prefix+struct.pack(f'<{len(offsets)}I',*offsets)+b''.join(parts)
def replace(z,name,index,content):
    for path,low,prefix,parts in segments(z,name):
        i=index-low
        if 0<=i<len(parts):
            part=parts[i]
            if content!=decode(part):
                # Use the loader's existing uncompressed path, preserve the MIME code.
                parts[i]=bytes([part[0]-127 if part[0]>=127 else part[0]])+content
                assert decode(parts[i])==content
            return path,join(prefix,parts)
    raise IndexError(index)
def catalog(z):
    d=blocks(z,'10')[0]
    n,=struct.unpack_from('<I',d)
    pos=4
    for i in range(n):
        id_,idx=struct.unpack_from('<ii',d,pos)
        pos+=8
        strings=[]
        for _ in range(2):
            size=d[pos]; pos+=1
            strings.append(d[pos:pos+size].decode('ascii'));pos+=size
        group,=struct.unpack_from('<i',d,pos);pos+=4
        yield dict(id=id_,index=idx,name=strings[0],pack=strings[1],group=group)
    assert pos==len(d)
if __name__=='__main__':
 with zipfile.ZipFile(JAR) as z:
    print(len(list(catalog(z))))
    for n in [str(x) for x in range(1,11)]+['EN']+[f's{x:02}' for x in range(1,11)]:
        try:
            for path,_,prefix,parts in segments(z,n):assert join(prefix,parts)==z.read(path)
            ds=blocks(z,n)
            print(n,len(ds),Counter(d[:2].hex() for d in ds).most_common(3))
        except Exception as e:print('ERROR',n,repr(e))
