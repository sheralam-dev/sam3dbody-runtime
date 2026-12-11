"""Small subprocess adapter suitable for Blender's bundled Python."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent

def command(video, output, models=None, backend=None):
    metadata = json.loads((ROOT / 'runtime.json').read_text())
    backend = backend or metadata['backend']
    if backend not in ('cpu', 'cuda'):
        raise ValueError('backend must be cpu or cuda')
    if backend == 'cuda' and metadata['backend'] != 'cuda':
        raise ValueError('CUDA requires the CUDA runtime package')
    video, output = Path(video).resolve(), Path(output).resolve()
    models = Path(models or ROOT / 'onnx').resolve()
    if not video.is_file():
        raise FileNotFoundError(video)
    manifest = json.loads((ROOT / 'models.json').read_text())
    for item in manifest['files']:
        if item['profile'] in ('shared', backend):
            path = models / item['name']
            if not path.is_file() or path.stat().st_size != item['size']:
                raise FileNotFoundError(f'Missing/incomplete {path}; run fetch_models.py --backend {backend}')
    output.parent.mkdir(parents=True, exist_ok=True)
    return [str(ROOT / 'bin/offline_sam_3dbody_render.exe'),
            '--from', str(video), '--bvh', str(output),
            '--onnx-dir', str(models), '--gguf', str(models / 'pipeline.gguf'),
            '--yolo', str(models / 'yolo.onnx'),
            '--bvh-template', str(ROOT / 'bvh/body_mhr.bvh'),
            '--cuda', '-1' if backend == 'cpu' else '0']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', required=True)
    parser.add_argument('--output', required=True, help='BVH base path; produces <stem>_<person-id>.bvh')
    parser.add_argument('--models')
    parser.add_argument('--backend', choices=['cpu', 'cuda'])
    args = parser.parse_args()
    env = dict(os.environ, SAM3D_AUTO_FETCH='0')
    subprocess.run(command(args.video, args.output, args.models, args.backend), cwd=ROOT, env=env, check=True)

if __name__ == '__main__':
    main()
