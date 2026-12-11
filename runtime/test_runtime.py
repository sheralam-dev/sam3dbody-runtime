"""Model-free binary/C ABI smoke test, run against the staged package."""
import ctypes
import os
from pathlib import Path
import sys

root = Path(sys.argv[1]).resolve()
with os.add_dll_directory(str(root / 'bin')):
    lib = ctypes.CDLL(str(root / 'bin/fast_sam_3dbody.dll'))
    for name in ['fsb_create', 'fsb_destroy', 'fsb_load', 'fsb_process_bgr']:
        getattr(lib, name)
print('Staged C ABI exports verified')
