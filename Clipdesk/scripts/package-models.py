"""Download pinned pretrained weights and prepare verified offline import packs."""
import hashlib
import json
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / 'models.json').read_text())
OUT = ROOT / 'dist/model-packs'


def package_models():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='clipdesk-models-') as temporary:
        for key, spec in CATALOG.items():
            source = Path(temporary) / spec['filename']
            for attempt in range(3):
                try:
                    digest = hashlib.sha256()
                    received = 0
                    with urlopen(spec['url'], timeout=120) as incoming, source.open('wb') as output:
                        while chunk := incoming.read(8 * 1024 * 1024):
                            received += len(chunk)
                            if received > spec['size']:
                                raise ValueError('Unexpected model size: ' + key)
                            digest.update(chunk)
                            output.write(chunk)
                    if received != spec['size'] or digest.hexdigest() != spec['sha256']:
                        raise ValueError('Model checksum mismatch: ' + key)
                    break
                except Exception:
                    source.unlink(missing_ok=True)
                    if attempt == 2:
                        raise
                    time.sleep(5)
            pieces = 2 if spec['size'] > 1900000000 else 1
            part_size = (spec['size'] + pieces - 1) // pieces
            with source.open('rb') as incoming:
                for part in range(1, pieces + 1):
                    suffix = '.part' + str(part) if pieces > 1 else ''
                    destination = OUT / ('Clipdesk-model-' + key + suffix + '.zip')
                    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
                        archive.write(ROOT / 'models.json', 'models.json')
                        license_name = 'Whisper-LICENSE' if key == 'whisper' else 'Qwen-LICENSE'
                        archive.write(ROOT / 'licenses' / license_name, 'licenses/' + license_name)
                        with archive.open('models/' + spec['filename'] + suffix, 'w', force_zip64=True) as output:
                            remaining = min(part_size, spec['size'] - (part - 1) * part_size)
                            while remaining:
                                chunk = incoming.read(min(8 * 1024 * 1024, remaining))
                                if not chunk:
                                    raise EOFError('Model changed during packaging')
                                output.write(chunk)
                                remaining -= len(chunk)
                    if destination.stat().st_size >= 2000000000:
                        raise ValueError('Model pack exceeds release asset limit')
                    print('Verified model pack:', destination.name, flush=True)
            source.unlink()
    with (OUT / 'SHA256SUMS-models.txt').open('w') as sums:
        for path in sorted(OUT.glob('*.zip')):
            with path.open('rb') as incoming:
                digest = hashlib.file_digest(incoming, 'sha256').hexdigest()
            sums.write(digest + '  ' + path.name + '\n')


if __name__ == '__main__':
    package_models()
