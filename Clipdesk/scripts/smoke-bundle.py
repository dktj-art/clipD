"""Check bundled executables on the target Mac before constructing the DMG."""
import subprocess
import sys
from pathlib import Path
bundle=Path(sys.argv[1])
for name in ('ffmpeg','ffprobe','whisper-cli','llama-server'):
    matches=list(bundle.rglob(name))
    if not matches:
        raise SystemExit('Missing bundled engine '+name)
    flag='-version' if name in ('ffmpeg','ffprobe') else '--help'
    subprocess.run([str(matches[0]),flag],check=True,stdout=subprocess.DEVNULL,timeout=30)
print('Bundled engines passed executable checks.')
