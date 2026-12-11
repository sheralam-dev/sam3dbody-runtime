import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import capture
import fetch_models

class AdapterTests(unittest.TestCase):
    def test_checksum_detects_same_length_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'model'
            item = dict(size=3, sha256=hashlib.sha256(b'abc').hexdigest())
            path.write_bytes(b'abc')
            self.assertTrue(fetch_models.verify(path, item))
            path.write_bytes(b'abd')
            self.assertFalse(fetch_models.verify(path, item))

    def test_command_and_preflight(self):
        with tempfile.TemporaryDirectory(prefix='sam runtime ') as folder:
            root = Path(folder)
            (root / 'runtime.json').write_text(json.dumps(dict(backend='cpu')))
            (root / 'models.json').write_text(json.dumps(dict(files=[dict(profile='cpu',name='test.onnx',size=3)])))
            (root / 'onnx').mkdir()
            video = root / 'input video.mp4'
            video.write_bytes(b'video')
            with patch.object(capture, 'ROOT', root):
                with self.assertRaises(FileNotFoundError):
                    capture.command(video, root / 'out/person.bvh')
                (root / 'onnx/test.onnx').write_bytes(b'abc')
                cmd = capture.command(video, root / 'out/person.bvh')
                self.assertEqual(cmd[cmd.index('--from')+1], str(video.resolve()))
                self.assertEqual(cmd[-2:], ['--cuda', '-1'])
                self.assertTrue((root / 'out').is_dir())
                with self.assertRaises(ValueError):
                    capture.command(video, root / 'out.bvh', backend='cuda')

if __name__ == '__main__':
    unittest.main()
