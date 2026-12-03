"""The restore downloader must never promote unchecked model bytes."""
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('restore_gyro', Path(__file__).parents[1] / 'restore/gyro-s/restore.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = b'known model fixture'
        self.entry = dict(relative='model.gguf', url='https://example.invalid/model', size=len(self.data), sha256=hashlib.sha256(self.data).hexdigest(), md5=hashlib.md5(self.data).hexdigest())

    def test_verified_download_is_promoted(self):
        with patch.object(module.urllib.request, 'urlopen', return_value=io.BytesIO(self.data)):
            module.acquire(self.root, self.entry)
        self.assertEqual((self.root/'model.gguf').read_bytes(), self.data)
        self.assertFalse((self.root/'model.gguf.download').exists())

    def test_corrupt_download_is_never_importable(self):
        with patch.object(module.urllib.request, 'urlopen', return_value=io.BytesIO(b'bad')):
            with self.assertRaises(ValueError): module.acquire(self.root, self.entry)
        self.assertFalse((self.root/'model.gguf').exists())

    def test_existing_mismatch_is_preserved_without_network(self):
        (self.root/'model.gguf').write_bytes(b'user file')
        with patch.object(module.urllib.request, 'urlopen') as network:
            with self.assertRaises(ValueError): module.acquire(self.root, self.entry)
            network.assert_not_called()
        self.assertEqual((self.root/'model.gguf').read_bytes(), b'user file')

if __name__ == '__main__': unittest.main()
