"""Create editable assembly, readable listings, and verify all original class files."""
import builtins, hashlib, json, os, runpy, sys, subprocess, urllib.request, zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=root/'work'/'code'
work.mkdir(exist_ok=True,parents=True)
rev='7022dbec4f3fea8423994b28b9410f8586129ce4'
archive=work/'krakatau.zip'
if not archive.exists():
    urllib.request.urlretrieve('https://codeload.github.com/Storyyeller/Krakatau/zip/'+rev,archive)
if hashlib.sha256(archive.read_bytes()).hexdigest()!='b5981314c3c84dd6c5998d69234fbe995e2e2f91a008918f7ade895062b8a36b':
    raise SystemExit('Krakatau source hash differs. Check the pinned release.')
if sys.argv[1:2]==['run']:
    # Compatibility shims for the Python 2 code paths in Krakatau.
    builtins.unicode=str
    builtins.xrange=range
    builtins.long=int
    sys.path.insert(0,str(work/('Krakatau-'+rev)))
    del sys.argv[:2]
    runpy.run_path(os.path.join(sys.path[0],sys.argv[0]),run_name='__main__')
    sys.exit()
with zipfile.ZipFile(archive) as src:src.extractall(work)
def run(*args):
    subprocess.run([sys.executable,str(Path(__file__).resolve()),'run',*args],check=True,stdout=subprocess.DEVNULL)
jar=root/'original/game.jar'
editable=work/'assembly'
listing=work/'readable'
classes=work/'classes'
if sys.argv[1:]==['assemble']:
    run('assemble.py','-r','-out',classes,editable)
    print('Experimental build only:',classes)
    sys.exit()
if editable.exists():
    raise SystemExit('Existing assembly preserved. Use assemble or move work/code/assembly before re-extracting.')
run('disassemble.py','-roundtrip','-out',editable,jar)
run('disassemble.py','-out',listing,jar)
run('assemble.py','-r','-out',classes,editable)
methods=[]
with zipfile.ZipFile(jar) as z:
    files=[n for n in z.namelist() if n.endswith('.class')]
    for name in files:
        if z.read(name)!=(classes/name).read_bytes():raise ValueError(name)
        cls=name[:-6]
        for line,text in enumerate((listing/(cls+'.j')).read_text('utf8').splitlines(),1):
            if text.startswith('.method '):
                methods.append(dict(owner=cls,signature=text.strip()[8:],line=line))
assert len(files)==19 and len(methods)==1046
(work/'methods.json').write_text(json.dumps(methods,indent=2),encoding='utf8')
print(len(files),'classes byte-identical;',len(methods),'methods indexed')
