"""Exercise overrides in a disposable project without editing the working tree."""
import shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    for folder in ['original','vendor','web','tools']:
        shutil.copytree(root/folder,base/folder)
    edits=base/'overrides'
    edits.mkdir()
    def build():
        return subprocess.run([sys.executable,str(base/'tools/build.py')],capture_output=True)
    expected=(base/'original/game.jar').read_bytes()
    jar=base/'dist/game.jar'
    assert build().returncode==0 and jar.read_bytes()==expected
    (edits/'EN').write_bytes(b'test-only')
    assert build().returncode==0
    with zipfile.ZipFile(jar) as changed, zipfile.ZipFile(base/'original/game.jar') as original:
        assert changed.read('EN')==b'test-only'
        assert all(changed.read(name)==original.read(name) for name in original.namelist() if name!='EN')
    (edits/'EN').unlink()
    assert build().returncode==0 and jar.read_bytes()==expected
    (edits/'invalid-entry').touch()
    assert build().returncode!=0
    print('Original, isolated override, restoration and invalid entry checks passed.')
