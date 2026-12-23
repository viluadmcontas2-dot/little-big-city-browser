"""Extract the reference entries into an ignored working directory."""
from pathlib import Path
import zipfile
root = Path(__file__).resolve().parents[1]
with zipfile.ZipFile(root/'original/game.jar') as jar:
    directory=root/'work'/'reference'
    directory.mkdir(parents=True,exist_ok=True)
    jar.extractall(directory)
    print(len(jar.namelist()), 'entries in', directory)
