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
    lib.fsb_create.restype = ctypes.c_void_p
    lib.fsb_destroy.argtypes = [ctypes.c_void_p]
    handle = lib.fsb_create()
    assert handle, 'C API pipeline creation failed'
    lib.fsb_destroy(handle)
    assert lib.fsb_result_size() > 0
print('Staged C ABI exports and pipeline lifecycle verified')
