import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from faceforge import hair_parts, local_cache, whats_new

ROOT = Path(__file__).resolve().parents[1]


class WhatsNewTest(unittest.TestCase):
    def test_shown_once_after_update_and_never_on_new_installation(self):
        new = {}
        self.assertFalse(whats_new.due(new, '0.74.0'))
        new['setup_done'] = True
        self.assertFalse(whats_new.due(new, '0.74.0'))
        old = {'setup_done': True}                      # updated from a version without this entry
        self.assertTrue(whats_new.due(old, '0.74.0'))
        self.assertFalse(whats_new.due(old, '0.74.0'))
        self.assertTrue(whats_new.due(old, '0.75.0'))

    def test_current_version_has_date_and_categories(self):
        version = (ROOT / 'FaceForge.pyw').read_text(encoding='utf-8').split("VERSION = '", 1)[1].split("'")[0]
        date, sections = whats_new.notes(ROOT / 'CHANGELOG.md', version)
        self.assertRegex(date, r'^\d{4}-\d{2}-\d{2}$')
        self.assertTrue(sections)

    def test_missing_notes_are_empty_not_an_error(self):
        self.assertEqual(whats_new.notes(ROOT / 'no-such-file.md', '0.74.0'), ('', []))
        self.assertEqual(whats_new.notes(ROOT / 'CHANGELOG.md', '9.9.9'), ('', []))

    def test_ear_reference_is_remembered_until_the_face_changes(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(local_cache, 'FOLDER', Path(temp) / 'cache'):
            face = Path(temp) / 'face'
            (face / '#Win').mkdir(parents=True)
            (face / '#Win' / 'face.fpk').write_bytes(b'a')
            with mock.patch('faceforge.hairmatch.reference_uvs', return_value={'left': [0.1, 0.2]}) as measure:
                for _ in range(2):
                    self.assertEqual(hair_parts._measure(face), {'left': [0.1, 0.2]})
                self.assertEqual(measure.call_count, 1)
                (face / '#Win' / 'face.fpk').write_bytes(b'ab')
                hair_parts._measure(face)
                self.assertEqual(measure.call_count, 2)

    def test_damaged_cache_is_ignored(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(local_cache, 'FOLDER', Path(temp)):
            (Path(temp) / 'view.json').write_text('{broken', encoding='utf-8')
            self.assertEqual(local_cache.load('view'), {})
            local_cache.store('view', 'mode', 'solid')
            self.assertEqual(local_cache.load('view'), {'mode': 'solid'})


if __name__ == '__main__':
    unittest.main()
