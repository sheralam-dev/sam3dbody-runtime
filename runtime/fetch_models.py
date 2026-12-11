"""Download separately licensed models; verify upstream SHA-256 before installation."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent

def verify(path, item):
    if not path.is_file() or path.stat().st_size != item['size']:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == item['sha256']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', choices=['cpu', 'cuda'], required=True)
    parser.add_argument('--models', type=Path, default=ROOT / 'onnx')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'models.json').read_text())
    items = [x for x in manifest['files'] if x['profile'] in ('shared', args.backend)]
    if args.list:
        print(json.dumps(items, indent=2))
        return
    args.models.mkdir(parents=True, exist_ok=True)
    for item in items:
        target = args.models / item['name']
        if verify(target, item):
            print(f"Verified {target.name}", flush=True)
            continue
        partial = target.with_name(target.name + '.part')
        url = manifest['base_url'] + '/' + item['name']
        print(f"Downloading {item['name']} ({item['size']:,} bytes)", flush=True)
        urllib.request.urlretrieve(url, partial)
        if not verify(partial, item):
            raise RuntimeError(f"Integrity check failed: {partial}; rerun to retry")
        partial.replace(target)
    print('Models ready.')

if __name__ == '__main__':
    main()
