"""Collect Homebrew metadata and source archives for a release."""
import importlib.metadata
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/'build/third-party-sources'
out.mkdir(parents=True,exist_ok=True)
packages=['ffmpeg-full']+subprocess.check_output(['brew','deps','--formula','ffmpeg-full'],text=True).split()
metadata=json.loads(subprocess.check_output(['brew','info','--json=v2',*packages],text=True))
(out/'homebrew-packages.json').write_text(json.dumps(metadata,indent=2))
for name in packages:
    subprocess.run(['brew','fetch','--build-from-source',name],check=True)
    cached=Path(subprocess.check_output(['brew','--cache','--build-from-source',name],text=True).strip())
    if cached.is_dir():
        # VCS formulae such as x264 are cached as Git checkouts.
        subprocess.run(['git','-C',str(cached),'archive','--format=tar.gz',
                        '--output='+str(out/(name.replace('/','-')+'-source.tar.gz')),'HEAD'],check=True)
    elif cached.is_file():
        shutil.copy2(cached,out/(name.replace('/','-')+'-'+cached.name))
    else:
        raise RuntimeError('Source archive missing for '+name)
for name in ('llama.cpp','whisper.cpp'):
    subprocess.run(['git','-C',str(root/'build/engines'/name),'archive','--format=tar',f'--output={out/name}.tar','HEAD'],check=True)
subprocess.run(['python','-m','pip','freeze'],stdout=(out/'python-packages.txt').open('w'),check=True)
licences=root/'licenses/python'
licences.mkdir(parents=True,exist_ok=True)
for distribution in importlib.metadata.distributions():
    for file in distribution.files or []:
        if any(word in file.name.lower() for word in ('license','licence','copying','notice')):
            source=Path(distribution.locate_file(file))
            if source.is_file() and source.stat().st_size<1024*1024:
                destination=licences/distribution.metadata['Name']
                destination.mkdir(exist_ok=True)
                shutil.copy2(source,destination/file.name)
(root/'dist').mkdir(exist_ok=True)
with tarfile.open(root/'dist/Clipdesk-third-party-sources.tar.gz','w:gz') as archive:
    archive.add(out,arcname='third-party-sources')
