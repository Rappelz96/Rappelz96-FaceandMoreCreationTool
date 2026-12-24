import tempfile
import unittest
from pathlib import Path

from faceforge import storage


class Storage(unittest.TestCase):
    def test_only_preview_pictures_are_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            keep = ['asset-library/index.json', 'models/model.onnx', 'hair_index.json', 'models/logo.png']
            gone = ['asset-library/a.png', 'asset-library/b.tmp', 'text_layers/x/c.png']
            for name in keep + gone:
                (cache / name).parent.mkdir(parents=True, exist_ok=True)
                (cache / name).write_bytes(b'1234')
            self.assertEqual(storage.usage(cache), dict(previews=12, models=8, other=8))
            self.assertEqual(storage.clear_previews(cache), 12)
            self.assertTrue(all((cache / n).exists() for n in keep))
            self.assertFalse(any((cache / n).exists() for n in gone))


if __name__ == '__main__':
    unittest.main()
