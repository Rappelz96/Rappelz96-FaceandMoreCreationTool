import json
import tempfile
import unittest
from pathlib import Path

from faceforge import hair_presets as hp


class PresetTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / 'presets' / 'hair_studio.json'

    def tearDown(self):
        self.dir.cleanup()

    def test_save_load_and_replace(self):
        self.assertEqual(hp.load(self.path), {})
        hp.save('  Kurz  schwarz ', '203191', 'schwarz', True, self.path)
        hp.save('Eigene', 125831, (12, 200, 255), False, self.path)
        items = hp.load(self.path)
        self.assertEqual(items['Kurz schwarz'], {'donor': '203191', 'colour': 'schwarz', 'beard': True})
        self.assertEqual(items['Eigene'], {'donor': '125831', 'colour': [12, 200, 255], 'beard': False})
        hp.save('Eigene', '1', None, False, self.path)
        self.assertEqual(hp.load(self.path)['Eigene']['colour'], None)

    def test_delete(self):
        hp.save('A', '1', None, False, self.path)
        self.assertTrue(hp.delete('A', self.path))
        self.assertFalse(hp.delete('A', self.path))
        self.assertEqual(hp.load(self.path), {})

    def test_bad_input_is_refused(self):
        for args in (('', '1'), ('x', ''), ('x', '1', 'nicht-eine-farbe'), ('x', '1', (1, 2)), ('x', '1', (1, 2, 300))):
            with self.assertRaises(hp.PresetError):
                hp.save(*args, path=self.path)
        self.assertFalse(self.path.exists())

    def test_damaged_file_and_bad_entries_read_as_empty(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{kaputt', 'utf-8')
        self.assertEqual(hp.load(self.path), {})
        self.path.write_text(json.dumps({'ok': {'donor': '1', 'colour': 'braun'}, 'bad': {'colour': 'x'}, 'bad2': 5}), 'utf-8')
        self.assertEqual(list(hp.load(self.path)), ['ok'])

    def test_name_is_cut_and_hex_is_parsed(self):
        name = hp.save('x' * 100, '1', None, False, self.path)
        self.assertEqual(len(name), hp.MAX_NAME)
        self.assertEqual(hp.parse_hex('#0a0B0c'), (10, 11, 12))
        self.assertIsNone(hp.parse_hex('12345'))
        self.assertIsNone(hp.parse_hex('gggggg'))
        self.assertEqual(hp.to_hex((10, 11, 12)), '#0a0b0c')
        self.assertEqual(hp.clean_colour('#ff0000'), [255, 0, 0])


if __name__ == '__main__':
    unittest.main()
