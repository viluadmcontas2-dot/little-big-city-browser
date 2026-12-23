"""Reader for the sprite tables read by m.a([BI)V. Offsets stay relative to decoded blocks."""
from packs import *
def parse(d):
    assert d[:2]==b'\xdf\x05'
    flags=struct.unpack_from('<I',d,2)[0]
    p=6
    def number(n=2):
        nonlocal p
        value=int.from_bytes(d[p:p+n],'little')
        p+=n
        assert p<=len(d)
        return value
    extra=number(4) if flags&4194304 else 0
    size=2 if flags&16 else 1
    modules=[]
    for i in range(number()):
        tag=number(1)
        if tag in (254,255,248):p+=4
        elif tag==247:p+=9
        elif tag==253:pass
        elif tag in (252,251):p+=4
        elif tag in (250,249):p+=12;modules.append((0,0));continue
        elif tag:raise ValueError('tag '+str(tag))
        elif flags&32:p+=4
        modules.append((number(size),number(size)))
        if tag in (252,251):p+=4
    def skip(stride):
        nonlocal p
        n=number()
        p+=stride*n
        return n
    coord=2 if flags&1024 else 1
    pieces=skip(2+2*coord+bool(extra&16)*2)
    if flags&32768:skip(4*coord)
    frames=skip(3+bool(flags&32768)+4*coord)
    keys=skip(3+(4 if flags&262144 else 2))
    animations=skip(3)
    pf=number()
    palettes=number(1)
    colors=number(1) or 256
    pal_offset=p
    p+=palettes*colors*{0x8888:4,0x4444:2,0x5515:2,0x6505:2,0x8808:3}[pf]
    codec=number()
    spans=[]
    for wh in modules:
        length=number(4 if flags&128 else 2)
        spans.append((p,length))
        p+=length
    assert p==len(d),(p,len(d))
    return dict(modules=modules,pieces=pieces,frames=frames,keys=keys,animations=animations,pf=pf,palettes=palettes,colors=colors,pal_offset=pal_offset,codec=codec,spans=spans)
if __name__=='__main__':
 with zipfile.ZipFile(JAR) as z:
    counts=Counter()
    for i in range(1,11):
        for j,d in enumerate(blocks(z,f's{i:02}')):
            try:
                a=parse(d)
                counts[a['pf'],a['codec']]+=1
            except Exception as e: counts[str(e)[:18]]+=1
    print(counts.most_common(14))
