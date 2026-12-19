import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from faceforge import asset_catalog as catalog
from faceforge.editor import write_json


class AssetCatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.cache = self.root / 'cache'
        self.first = self.root / 'a'
        self.second = self.root / 'b'
        for root in (self.first, self.second):
            folder = root / '123' / '#Win'
            folder.mkdir(parents=True)
            (folder / 'face.fpk').write_bytes(b'broken example')

    def test_duplicates_invalid_and_unavailable(self):
        records, unavailable = catalog.scan([self.first, self.first, self.second, self.root / 'missing'], self.cache)
        self.assertEqual(len(records), 2)
        self.assertEqual(len(unavailable), 1)
        self.assertTrue(all(record['duplicate'] and record['issues'] for record in records.values()))
        self.assertTrue(all(not catalog.matches(record, '', 'hair', '', '', {}) for record in records.values()))

    def test_cache_reuse_and_invalidation(self):
        with patch.object(catalog, 'reference_uvs', return_value={'top': [0, 0]}), patch.object(
                catalog, 'inspect', side_effect=lambda folder, roots, files, ref: {
                    'files': files, 'models': ['face_high.fmdl'], 'types': ['bald'],
                    'external': False, 'issues': [], 'colour': None}) as inspect:
            records, _ = catalog.scan([self.first], self.cache)
            key = next(iter(records))
            self.assertEqual(inspect.call_count, 1)
            catalog.scan([self.first], self.cache)
            self.assertEqual(inspect.call_count, 1)
            (self.first / '123/#Win/face.fpk').write_bytes(b'changed')
            records, _ = catalog.scan([self.first], self.cache)
            self.assertEqual(inspect.call_count, 2)
            (self.cache / 'thumbnail.png').touch()
            catalog.scan([self.first], self.cache, rebuild=True)
            self.assertEqual(inspect.call_count, 3)
            self.assertFalse((self.cache / 'thumbnail.png').exists())
        self.assertTrue(catalog.matches(records[key], 'Retro', 'hair', 'bald', '', {key: {'category': 'Retro'}}))
        self.assertFalse(catalog.matches(records[key], '', 'hair', '', 'brown', {}))

    def test_textured_donor_preview_cache_and_invalidation(self):
        import numpy as np
        folder = self.first / '123'
        with patch('faceforge.head.Head') as head:
            head.return_value.render.return_value = {'image': np.zeros((96, 96, 3), dtype=np.uint8)}
            first = catalog.donor_thumbnail(folder, 96, self.cache)
            self.assertEqual(first.size, (96, 96))
            self.assertEqual(catalog.donor_thumbnail(folder, 96, self.cache).tobytes(), first.tobytes())
            self.assertEqual(head.call_count, 1)
            (folder / '#Win/face.fpk').write_bytes(b'changed content')
            self.assertIsNotNone(catalog.donor_thumbnail(folder, 96, self.cache))
            self.assertEqual(head.call_count, 2)

    def test_preferences_and_cancellation(self):
        state = self.root / 'asset-library.json'
        write_json(state, {'face': {'favorite': True, 'recent': '2026-01-01', 'category': 'Retro'}})
        self.assertTrue(catalog.read_dict(state)['face']['favorite'])
        self.assertIsNone(catalog.scan([self.first], self.cache, cancelled=lambda: True))
        self.assertFalse(self.cache.exists())
